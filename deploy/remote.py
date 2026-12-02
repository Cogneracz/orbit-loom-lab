"""Optional enrolled SSH transport with operator-side live HTTP proof."""

import base64
import json
from pathlib import Path
import re
import shlex
import struct
import subprocess
import tempfile

from deploy.archive import MAX_COMPRESSED, inspect_extract, sha256_file
from deploy.context import Context
from deploy.http_verify import verify_http

ALIAS = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*\Z")
MODULES = ("archive.py", "context.py", "http_verify.py", "release.py")


def _invoke(phase, context, settings, modules, artifact, bootstrap, previous=None):
    header = {
        "action": phase, "moduleSizes": {name: len(body) for name, body in modules.items()},
        "artifactSize": len(artifact), "releaseRoot": str(settings.release_root),
        "publicUrl": settings.public_url, "previous": previous,
        "context": {
            "RIVET_ENVIRONMENT_ID": context.environment_id,
            "RIVET_DEPLOYMENT_ID": context.deployment_id,
            "RIVET_SOURCE_REVISION": context.source_revision,
            "RIVET_ARTIFACT_KIND": "file",
            "RIVET_ARTIFACT_REFERENCE": context.reference,
            "RIVET_ARTIFACT_DIGEST": context.digest,
        },
    }
    encoded = json.dumps(header, separators=(",", ":")).encode()
    if len(encoded) > 8192:
        raise ValueError("transport header too large")
    frame = struct.pack(">I", len(encoded)) + encoded + b"".join(modules[name] for name in MODULES) + artifact
    command = ["ssh", "-o", "StrictHostKeyChecking=yes", "-o", "BatchMode=yes", "-o", "ForwardAgent=no",
               settings.ssh_target, "python3 -c " + shlex.quote(bootstrap)]
    completed = subprocess.run(command, input=frame, capture_output=True, timeout=60, check=False)
    if completed.returncode != 0:
        raise ValueError("remote release failed")
    return json.loads(completed.stdout)


def _prove(settings, context, archive, directory):
    directory.mkdir()
    site = directory / "site"
    inventory = inspect_extract(archive, context.digest, context.source_revision, site)
    (site / "release.json").write_text(json.dumps(context.identity, sort_keys=True, separators=(",", ":")) + "\n")
    return verify_http(settings, context, site, inventory)


def run_remote(action, context, settings):
    if not settings.ssh_target or not ALIAS.fullmatch(settings.ssh_target) or len(settings.ssh_target) > 128:
        raise ValueError("unsafe SSH alias")
    cache = settings.artifact_cache / (context.digest + ".tar.gz")
    if cache.is_symlink() or cache.stat().st_size > MAX_COMPRESSED or sha256_file(cache) != context.digest:
        raise ValueError("local artifact digest mismatch")
    source = Path(__file__).parent
    modules = {name: (source / name).read_bytes() for name in MODULES}
    artifact = cache.read_bytes()
    bootstrap = (source / "bootstrap.py").read_text()
    with tempfile.TemporaryDirectory() as temporary:
        local = Path(temporary)
        inventory = inspect_extract(cache, context.digest, context.source_revision, local / "site")
        (local / "site" / "release.json").write_text(json.dumps(context.identity, sort_keys=True, separators=(",", ":")) + "\n")
        prepared = _invoke("prepare-" + action, context, settings, modules, artifact, bootstrap)
        previous = prepared["previous"]
        try:
            verify_http(settings, context, local / "site", inventory)
            result = _invoke("confirm", context, settings, modules, artifact, bootstrap, previous)
            if result != {**context.identity, "healthy": True}:
                raise ValueError("invalid remote runtime result")
            return result
        except Exception:
            restored = _invoke("abort", context, settings, modules, artifact, bootstrap, previous)
            if restored != {"restored": previous}:
                raise ValueError("remote compensation failed")
            if previous is not None and previous != context.digest:
                stored = prepared["previousInventory"]["identity"]
                prior = Context(stored["environmentId"], "retained", stored["sourceRevision"], stored["artifact"]["reference"], previous)
                prior_archive = local / "prior.tar.gz"
                prior_archive.write_bytes(base64.b64decode(prepared["previousArchive"], validate=True))
                _prove(settings, prior, prior_archive, local / "prior")
            raise

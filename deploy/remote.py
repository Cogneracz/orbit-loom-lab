"""Optional enrolled SSH transport for the canonical release policy."""

import json
from pathlib import Path
import re
import shlex
import struct
import subprocess
import tempfile

from deploy.archive import MAX_COMPRESSED, inspect_extract, sha256_file

ALIAS = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*\Z")
MODULES = ("archive.py", "context.py", "http_verify.py", "release.py")


def run_remote(action, context, settings):
    if not settings.ssh_target or not ALIAS.fullmatch(settings.ssh_target) or len(settings.ssh_target) > 128:
        raise ValueError("unsafe SSH alias")
    cache = settings.artifact_cache / (context.digest + ".tar.gz")
    if cache.is_symlink() or cache.stat().st_size > MAX_COMPRESSED or sha256_file(cache) != context.digest:
        raise ValueError("local artifact digest mismatch")
    with tempfile.TemporaryDirectory() as temporary:
        inspect_extract(cache, context.digest, context.source_revision, Path(temporary) / "site")
    source = Path(__file__).parent
    modules = {name: (source / name).read_bytes() for name in MODULES}
    artifact = cache.read_bytes()
    header = {
        "action": action, "moduleSizes": {name: len(body) for name, body in modules.items()},
        "artifactSize": len(artifact), "releaseRoot": str(settings.release_root),
        "publicUrl": settings.public_url,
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
    bootstrap = (source / "bootstrap.py").read_text()
    command = ["ssh", "-o", "StrictHostKeyChecking=yes", "-o", "BatchMode=yes", "-o", "ForwardAgent=no",
               settings.ssh_target, "python3.14 -c " + shlex.quote(bootstrap)]
    completed = subprocess.run(command, input=frame, capture_output=True, timeout=60, check=False)
    if completed.returncode != 0:
        raise ValueError("remote release failed")
    result = json.loads(completed.stdout)
    if result != {**context.identity, "healthy": True}:
        raise ValueError("invalid remote runtime result")
    return result

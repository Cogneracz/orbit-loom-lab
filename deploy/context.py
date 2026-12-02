"""Validate operator identity and private release settings."""

from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
from urllib.parse import urlsplit

REVISION = re.compile(r"[0-9a-f]{40}\Z")
DIGEST = re.compile(r"[0-9a-f]{64}\Z")
ENVIRONMENT = re.compile(r"orbit-loom-lab:(?:qa|staging)\Z")


@dataclass(frozen=True)
class Context:
    environment_id: str
    deployment_id: str
    source_revision: str
    reference: str
    digest: str

    @property
    def identity(self):
        return {"schemaVersion": "rivet.runtime.v1", "environmentId": self.environment_id,
                "sourceRevision": self.source_revision,
                "artifact": {"kind": "file", "reference": self.reference, "digest": "sha256:" + self.digest}}


@dataclass(frozen=True)
class Settings:
    release_root: Path
    artifact_cache: Path
    public_url: str
    ssh_target: str | None = None


def load_context(environ):
    environment_id = environ.get("RIVET_ENVIRONMENT_ID", "")
    revision = environ.get("RIVET_SOURCE_REVISION", "")
    reference = environ.get("RIVET_ARTIFACT_REFERENCE", "")
    digest = environ.get("RIVET_ARTIFACT_DIGEST", "")
    if not ENVIRONMENT.fullmatch(environment_id):
        raise ValueError("invalid environment identity")
    deployment_id = environ.get("RIVET_DEPLOYMENT_ID", "")
    if not deployment_id or len(deployment_id) > 128 or any(ord(char) < 33 or ord(char) > 126 for char in deployment_id):
        raise ValueError("invalid deployment identity")
    if not REVISION.fullmatch(revision) or reference != f"orbit-loom-{revision}.tar.gz" or environ.get("RIVET_ARTIFACT_KIND") != "file":
        raise ValueError("invalid source artifact identity")
    if digest.startswith("sha256:"):
        digest = digest[7:]
    if not DIGEST.fullmatch(digest):
        raise ValueError("invalid artifact digest")
    return Context(environment_id, deployment_id, revision, reference, digest)


def _absolute_unlinked(value):
    path = Path(value)
    if not path.is_absolute() or path == Path(path.anchor) or ".." in path.parts:
        raise ValueError("unsafe operator path")
    cursor = Path(path.anchor)
    for part in path.parts[1:]:
        cursor /= part
        if cursor.is_symlink():
            raise ValueError("symlink operator path")
    return path


def load_settings(context, environ):
    names = {"releaseRoot": "ORBIT_RELEASE_ROOT", "artifactCache": "ORBIT_ARTIFACT_CACHE", "publicUrl": "ORBIT_PUBLIC_URL"}
    values = {key: environ.get(variable) for key, variable in names.items()}
    home = _absolute_unlinked(environ.get("HOME", str(Path.home())))
    config_directory = home / ".config" / "orbit-loom" / "rivet"
    config = _absolute_unlinked(str(config_directory / (context.environment_id + ".json")))
    if config.exists() or any(value is None for value in values.values()):
        if config.is_symlink() or not config.is_file() or config.stat().st_uid != os.geteuid() or config.stat().st_mode & 0o077:
            raise ValueError("invalid private configuration")
        private = json.loads(config.read_text())
        if not isinstance(private, dict):
            raise ValueError("invalid private configuration")
        for key in names:
            values[key] = values[key] if values[key] is not None else private.get(key)
        ssh_target = private.get("sshTarget")
    else:
        ssh_target = None
    if not all(isinstance(value, str) and value for value in values.values()):
        raise ValueError("missing operator setting")
    root = _absolute_unlinked(values["releaseRoot"])
    cache = _absolute_unlinked(values["artifactCache"])
    for excluded in (home, config_directory, cache, Path.cwd().resolve()):
        if root == excluded or root in excluded.parents or excluded in root.parents:
            raise ValueError("release root overlaps another boundary")
    if root.exists() and (not root.is_dir() or (any(root.iterdir()) and not (root / ".orbit-loom-root").is_file())):
        raise ValueError("release root is not dedicated")
    if root.exists() and (root.stat().st_uid != os.geteuid() or root.stat().st_mode & 0o022):
        raise ValueError("release root ownership is unsafe")
    parsed = urlsplit(values["publicUrl"])
    if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("invalid public URL")
    if parsed.scheme == "http" and parsed.hostname not in ("localhost", "127.0.0.1", "::1"):
        raise ValueError("public URL requires HTTPS")
    if ssh_target is not None and not isinstance(ssh_target, str):
        raise ValueError("invalid SSH target")
    return Settings(root, cache, values["publicUrl"], ssh_target)

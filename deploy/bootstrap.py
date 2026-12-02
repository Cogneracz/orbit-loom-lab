"""Fixed SSH bootstrap: receive bounded trusted policy modules and one artifact."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import sys
import tempfile

MODULES = ("archive.py", "context.py", "http_verify.py", "release.py")
MAX_ARTIFACT = 32 * 1024 * 1024
MAX_MODULE = 256 * 1024


def read_exact(size):
    data = sys.stdin.buffer.read(size)
    if len(data) != size:
        raise ValueError("truncated transport frame")
    return data


def main():
    header_size = struct.unpack(">I", read_exact(4))[0]
    if header_size > 8192:
        raise ValueError("transport header too large")
    header = json.loads(read_exact(header_size))
    sizes = header["moduleSizes"]
    if set(sizes) != set(MODULES) or any(type(size) is not int or size < 1 or size > MAX_MODULE for size in sizes.values()):
        raise ValueError("invalid transport modules")
    artifact_size = header["artifactSize"]
    if type(artifact_size) is not int or artifact_size < 1 or artifact_size > MAX_ARTIFACT:
        raise ValueError("invalid transport artifact size")
    if header["action"] not in ("prepare-activate", "prepare-verify", "prepare-rollback", "confirm", "abort"):
        raise ValueError("invalid transport action")
    root = Path(header["releaseRoot"])
    if not root.is_absolute() or ".." in root.parts or root == Path(root.anchor):
        raise ValueError("invalid release root")
    cursor = Path(root.anchor)
    for part in root.parts[1:]:
        cursor /= part
        if cursor.is_symlink():
            raise ValueError("symlink release root")
    for excluded in (Path.home(), Path.cwd()):
        if root == excluded or root in excluded.parents or excluded in root.parents:
            raise ValueError("release root overlaps operator boundary")
    environment = header["context"].get("RIVET_ENVIRONMENT_ID", "")
    if environment not in ("orbit-loom-lab:qa", "orbit-loom-lab:staging"):
        raise ValueError("foreign environment")
    marker = root / ".orbit-loom-root"
    if root.exists() and (not root.is_dir() or root.stat().st_uid != os.geteuid() or root.stat().st_mode & 0o022 or marker.is_symlink() or (any(root.iterdir()) and marker.read_text() != environment + "\n")):
        raise ValueError("foreign release root")
    if header["action"] != "prepare-activate" and not (root / ".orbit-loom-root").is_file():
        raise ValueError("release root is not initialized")
    modules = {name: read_exact(sizes[name]) for name in MODULES}
    artifact = read_exact(artifact_size)
    if sys.stdin.buffer.read(1):
        raise ValueError("trailing transport bytes")
    digest = header["context"].get("RIVET_ARTIFACT_DIGEST", "").removeprefix("sha256:")
    if hashlib.sha256(artifact).hexdigest() != digest:
        raise ValueError("destination artifact digest mismatch")
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not marker.exists():
        marker.write_text(environment + "\n")
        marker.chmod(0o400)
    staging = root / ".staging"
    if staging.is_symlink():
        raise ValueError("symlink release directory")
    staging.mkdir(mode=0o700, exist_ok=True)
    if not staging.is_dir():
        raise ValueError("invalid release directory")
    if staging.stat().st_uid != os.geteuid() or staging.stat().st_mode & 0o077:
        raise ValueError("release directory is not private")
    stage = Path(tempfile.mkdtemp(dir=staging, prefix="transport-"))
    try:
        package = stage / "deploy"
        package.mkdir(mode=0o700)
        (package / "__init__.py").write_text("")
        for name, body in modules.items():
            (package / name).write_bytes(body)
        cache = stage / "cache"
        cache.mkdir(mode=0o700)
        (cache / (digest + ".tar.gz")).write_bytes(artifact)
        sys.path.insert(0, str(stage))
        from deploy.context import Settings, load_context
        from deploy.release import run
        context = load_context(header["context"])
        settings = Settings(root, cache, header["publicUrl"])
        result = run(header["action"], context, settings, header.get("previous"))
        print(json.dumps(result, sort_keys=True, separators=(",", ":")))
    finally:
        shutil.rmtree(stage)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"remote release failed: {type(error).__name__}", file=sys.stderr)
        sys.exit(1)

"""Fixed SSH bootstrap: receive bounded trusted policy modules and one artifact."""

import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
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


def admit_root(value, environment, action):
    # Repeat lexical admission here: transported modules are not available before safe writes.
    if not isinstance(value, str):
        raise ValueError("invalid release root")
    pure = PurePosixPath(value)
    if (pure.anchor != "/" or str(pure) != value or value == "/" or ".." in pure.parts
            or "\\" in value or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in value)):
        raise ValueError("invalid release root")
    root = Path(value)
    for path in (*reversed(root.parents), root):
        if path.is_symlink():
            raise ValueError("symlink release root")
    home, cwd = Path.home().resolve(), Path.cwd().resolve()
    for boundary in (home, cwd):
        if root == boundary or root in boundary.parents:
            raise ValueError("release root overlaps login boundary")
    protected = [home / name for name in (
        ".ssh", ".gnupg", ".aws", ".azure", ".kube", ".docker", ".config", ".cache",
        ".local/bin", ".local/share", ".local/state", ".netrc", ".git-credentials",
    )]
    protected.extend(Path(name) for name in ("/etc", "/usr", "/bin", "/sbin", "/lib", "/lib64",
                                            "/boot", "/dev", "/proc", "/sys", "/run", "/var/run", "/var/cache", "/var/lib"))
    for name in ("XDG_CONFIG_HOME", "XDG_CACHE_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME",
                 "XDG_RUNTIME_DIR", "ORBIT_ARTIFACT_CACHE", "GIT_WORK_TREE", "GIT_DIR", "GIT_COMMON_DIR"):
        value = os.environ.get(name)
        if value and Path(value).is_absolute():
            protected.append(Path(value))
    for name in ("XDG_CONFIG_DIRS", "XDG_DATA_DIRS"):
        protected.extend(Path(value) for value in os.environ.get(name, "").split(":") if Path(value).is_absolute())
    if os.environ.get("SSH_AUTH_SOCK"):
        protected.append(Path(os.environ["SSH_AUTH_SOCK"]).parent)
    for boundary in protected:
        for path in (boundary, boundary.resolve()):
            if root == path or root in path.parents or path in root.parents:
                raise ValueError("release root overlaps protected boundary")
    for path in (root, *root.parents):
        if (path / ".git").exists() or (path / ".git").is_symlink():
            raise ValueError("release root overlaps source checkout")
    if environment not in ("orbit-loom-lab:qa", "orbit-loom-lab:staging"):
        raise ValueError("foreign environment")
    marker = root / ".orbit-loom-root"
    if not root.exists():
        if home in root.parents or cwd in root.parents or action != "prepare-activate":
            raise ValueError("release root must be preprovisioned")
        return root
    info = root.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) != 0o700:
        raise ValueError("release root is not private")
    entries = {path.name for path in root.iterdir()}
    if marker.is_symlink():
        raise ValueError("invalid root marker")
    if marker.exists():
        info = marker.lstat()
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid()
                or stat.S_IMODE(info.st_mode) != 0o400 or info.st_nlink != 1
                or marker.read_text() != environment + "\n"):
            raise ValueError("invalid root marker")
    elif entries or action != "prepare-activate":
        raise ValueError("release root is not initialized")
    if entries - {".orbit-loom-root", "releases", ".staging", ".verified", "current", ".writer.lock", ".pending.json"}:
        raise ValueError("unrelated release root contents")
    for name in entries - {".orbit-loom-root", "current"}:
        info = (root / name).lstat()
        directory = name in ("releases", ".staging", ".verified")
        expected_mode = 0o700 if directory else 0o600 if name == ".writer.lock" else 0o400
        if (not (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode))
                or info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) != expected_mode
                or (not directory and info.st_nlink != 1)):
            raise ValueError("unsafe release control")
    if "current" in entries:
        current = root / "current"
        if not current.is_symlink() or not re.fullmatch(r"releases/[0-9a-f]{64}/site", os.readlink(current)):
            raise ValueError("invalid current pointer")
    return root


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
    environment = header["context"].get("RIVET_ENVIRONMENT_ID", "")
    root = admit_root(header["releaseRoot"], environment, header["action"])
    marker = root / ".orbit-loom-root"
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

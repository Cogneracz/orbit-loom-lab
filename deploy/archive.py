"""Deterministic site archives and bounded admission for one Orbit Loom release."""

import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import tarfile
import tempfile

MAX_COMPRESSED = 32 * 1024 * 1024
MAX_TAR = 128 * 1024 * 1024
MAX_FILE = 16 * 1024 * 1024
MAX_PAYLOAD = 64 * 1024 * 1024
MAX_MEMBERS = 2048
MAX_NAME = 240
MAX_DEPTH = 12


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def copy_verified_cache(cache, destination, expected_digest):
    fd = os.open(cache, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    digest = hashlib.sha256()
    copied = 0
    with os.fdopen(fd, "rb") as source:
        if not stat.S_ISREG(os.fstat(source.fileno()).st_mode):
            raise ValueError("cache entry is not a regular file")
        with Path(destination).open("xb") as output:
            while chunk := source.read(min(1024 * 1024, MAX_COMPRESSED - copied + 1)):
                copied += len(chunk)
                if copied > MAX_COMPRESSED:
                    raise ValueError("compressed artifact exceeds limit")
                digest.update(chunk)
                output.write(chunk)
    if digest.hexdigest() != expected_digest:
        raise ValueError("cache artifact digest mismatch")
    return Path(destination)


def _safe_name(name):
    if not name or len(name.encode("utf-8")) > MAX_NAME or len(name.split("/")) > MAX_DEPTH:
        raise ValueError("unsafe archive name")
    if name.startswith("/") or "\\" in name or any(part in ("", ".", "..") for part in name.split("/")):
        raise ValueError("unsafe archive path")
    if any(ord(char) < 32 or ord(char) == 127 for char in name):
        raise ValueError("unsafe archive control character")


def package_site(site, output):
    site = Path(site)
    output = Path(output)
    if site.is_symlink() or not site.is_dir():
        raise ValueError("unsupported site root")
    names = sorted(path.relative_to(site).as_posix() for path in site.rglob("*"))
    if len(names) > MAX_MEMBERS:
        raise ValueError("too many archive members")
    payload = 0
    with tempfile.NamedTemporaryFile(dir=output.parent, delete=False) as temporary:
        candidate = Path(temporary.name)
    try:
        with candidate.open("wb") as raw:
            with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0, compresslevel=9) as compressed:
                with tarfile.open(fileobj=compressed, mode="w|", format=tarfile.USTAR_FORMAT) as archive:
                    for name in names:
                        _safe_name(name)
                        path = site / name
                        mode = path.lstat().st_mode
                        if stat.S_ISLNK(mode) or not (stat.S_ISDIR(mode) or stat.S_ISREG(mode)):
                            raise ValueError("unsupported site entry")
                        directory = stat.S_ISDIR(mode)
                        size = 0 if directory else path.stat().st_size
                        payload += size
                        if size > MAX_FILE or payload > MAX_PAYLOAD:
                            raise ValueError("site payload exceeds limit")
                        if name == "release.json":
                            raise ValueError("release metadata cannot enter archive")
                        info = tarfile.TarInfo(name + "/" if directory else name)
                        info.type = tarfile.DIRTYPE if directory else tarfile.REGTYPE
                        info.size = size
                        info.mode = 0o755 if directory else 0o644
                        info.uid = info.gid = info.mtime = 0
                        info.uname = info.gname = ""
                        with path.open("rb") if not directory else io.BytesIO() as data:
                            archive.addfile(info, None if directory else data)
        if candidate.stat().st_size > MAX_COMPRESSED:
            raise ValueError("compressed archive exceeds limit")
        os.replace(candidate, output)
    finally:
        candidate.unlink(missing_ok=True)
    return sha256_file(output)


def inspect_extract(archive_path, expected_digest, source_revision, destination):
    """Verify a private archive copy before parsing; extract only into private staging."""
    archive_path = Path(archive_path)
    destination = Path(destination)
    if archive_path.stat().st_size > MAX_COMPRESSED or sha256_file(archive_path) != expected_digest:
        raise ValueError("archive digest or size mismatch")
    expanded = destination.parent / "expanded.tar"
    try:
        with gzip.open(archive_path, "rb") as compressed, expanded.open("xb") as output:
            total = 0
            while chunk := compressed.read(1024 * 1024):
                total += len(chunk)
                if total > MAX_TAR:
                    raise ValueError("expanded archive exceeds limit")
                output.write(chunk)
        destination.mkdir(mode=0o700)
        inventory = {}
        seen = set()
        files = set()
        payload = 0
        count = 0
        with tarfile.open(expanded, "r:") as archive:
            if archive.pax_headers:
                raise ValueError("extended metadata refused")
            for member in archive:
                count += 1
                if count > MAX_MEMBERS or member.pax_headers or getattr(member, "sparse", None):
                    raise ValueError("archive metadata exceeds policy")
                directory = member.isdir()
                name = member.name[:-1] if directory and member.name.endswith("/") else member.name
                _safe_name(name)
                folded = name.casefold()
                if folded in seen or name == "release.json" or name.startswith("release.json/"):
                    raise ValueError("duplicate or forbidden archive member")
                if any("/".join(name.split("/")[:i]).casefold() in files for i in range(1, len(name.split("/")))):
                    raise ValueError("file and directory conflict")
                if not (directory or member.isfile()) or member.mode & ~0o777:
                    raise ValueError("unsupported archive member")
                filtered = tarfile.data_filter(member, str(destination))
                if filtered is None or filtered.name != member.name:
                    raise ValueError("archive filter refused member")
                if not directory:
                    if any(previous.startswith(folded + "/") for previous in seen):
                        raise ValueError("file and directory conflict")
                    payload += member.size
                    if member.size > MAX_FILE or payload > MAX_PAYLOAD:
                        raise ValueError("archive payload exceeds limit")
                    files.add(folded)
                seen.add(folded)
                target = destination / name
                if directory:
                    target.mkdir(parents=True, exist_ok=True)
                    target.chmod(0o755)
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                source = archive.extractfile(member)
                if source is None:
                    raise ValueError("missing archive member payload")
                digest = hashlib.sha256()
                remaining = member.size
                fd = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
                with os.fdopen(fd, "wb") as output:
                    while remaining:
                        chunk = source.read(min(1024 * 1024, remaining))
                        if not chunk:
                            raise ValueError("truncated member")
                        output.write(chunk)
                        digest.update(chunk)
                        remaining -= len(chunk)
                target.chmod(0o644)
                inventory[name] = digest.hexdigest()
        source_data = json.loads((destination / "source.json").read_text())
        if source_data.get("sourceRevision") != source_revision:
            raise ValueError("source revision mismatch")
        if not (destination / "index.html").is_file() or not (destination / "wasm_exec.js").is_file() or not (destination / "transit.wasm").is_file() or not any(name.startswith("assets/") and name.endswith(".js") for name in inventory):
            raise ValueError("required site assets missing")
        return inventory
    finally:
        expanded.unlink(missing_ok=True)

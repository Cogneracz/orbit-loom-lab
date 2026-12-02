"""One local activation, HTTP verification and verified rollback policy."""

import fcntl
import json
import os
from pathlib import Path
import re
import secrets
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from deploy.archive import copy_verified_cache, inspect_extract, sha256_file
from deploy.context import load_context, load_settings
from deploy.http_verify import verify_http


def _record(path, value):
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", dir=Path(path).parent, prefix=".record-", delete=False) as output:
            temporary = output.name
            os.fchmod(output.fileno(), 0o400)
            json.dump(value, output, sort_keys=True, separators=(",", ":"))
            output.write("\n")
        os.link(temporary, path)
    finally:
        if temporary is not None:
            Path(temporary).unlink(missing_ok=True)


def _prepare_root(settings, context):
    root = settings.release_root
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    if root.stat().st_uid != os.geteuid() or root.stat().st_mode & 0o022:
        raise ValueError("release root ownership is unsafe")
    marker = root / ".orbit-loom-root"
    if marker.exists():
        if marker.is_symlink() or marker.read_text() != context.environment_id + "\n":
            raise ValueError("foreign release root")
    elif any(root.iterdir()):
        raise ValueError("unmarked release root")
    else:
        marker.write_text(context.environment_id + "\n")
        marker.chmod(0o400)
    for name in ("releases", ".staging", ".verified"):
        directory = root / name
        if directory.is_symlink():
            raise ValueError("symlink release directory")
        directory.mkdir(mode=0o700, exist_ok=True)
        if not directory.is_dir():
            raise ValueError("invalid release directory")
        if directory.stat().st_uid != os.geteuid() or directory.stat().st_mode & 0o077:
            raise ValueError("release directory is not private")
    return root


def _pointer(root):
    pointer = root / "current"
    if not pointer.exists() and not pointer.is_symlink():
        return None
    if not pointer.is_symlink():
        raise ValueError("unowned current pointer")
    target = os.readlink(pointer)
    match = re.fullmatch(r"releases/([0-9a-f]{64})/site", target)
    if not match or not (root / target).is_dir():
        raise ValueError("invalid current pointer")
    return match.group(1)


def _select(root, digest):
    temporary = root / (".current-" + secrets.token_hex(12))
    try:
        temporary.symlink_to(f"releases/{digest}/site")
        os.replace(temporary, root / "current")
    finally:
        temporary.unlink(missing_ok=True)


def _candidate_archive(settings, context, stage):
    cache = settings.artifact_cache / (context.digest + ".tar.gz")
    return copy_verified_cache(cache, stage / "artifact.tar.gz", context.digest)


def _regular_retained_file(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("retained release contains a non-regular file")


def _retained(root, context, require_verified=False):
    directory = root / "releases" / context.digest
    if not directory.is_dir() or directory.is_symlink():
        raise ValueError("release is not retained")
    if (directory / "site").is_symlink():
        raise ValueError("retained release contains a link")
    for name in ("inventory.json", "artifact.tar.gz"):
        _regular_retained_file(directory / name)
    _regular_retained_file(directory / "site" / "release.json")
    stored = json.loads((directory / "inventory.json").read_text())
    if stored.get("identity") != context.identity:
        raise ValueError("retained identity mismatch")
    if sha256_file(directory / "artifact.tar.gz") != context.digest:
        raise ValueError("retained archive changed")
    inventory = stored["files"]
    entries = list((directory / "site").rglob("*"))
    if (directory / "site").stat().st_mode & 0o777 != 0o500:
        raise ValueError("retained site directory changed")
    if any(path.is_symlink() for path in entries):
        raise ValueError("retained release contains a link")
    if any(not path.is_dir() and not path.is_file() for path in entries):
        raise ValueError("retained site contains an unsupported entry")
    directories = sorted(path.relative_to(directory / "site").as_posix() for path in entries if path.is_dir())
    if stored.get("directories") != directories or any(path.stat().st_mode & 0o777 != 0o500 for path in entries if path.is_dir()):
        raise ValueError("retained directory changed")
    if not isinstance(inventory, dict) or set(inventory) != {path.relative_to(directory / "site").as_posix() for path in entries if path.is_file()} - {"release.json"}:
        raise ValueError("retained inventory changed")
    for name, digest in inventory.items():
        file = directory / "site" / name
        if file.stat().st_mode & 0o777 != 0o400 or sha256_file(file) != digest:
            raise ValueError("retained file changed")
    if json.loads((directory / "site" / "release.json").read_text()) != context.identity:
        raise ValueError("retained release metadata changed")
    if require_verified:
        record = root / ".verified" / (context.digest + ".json")
        if record.is_symlink() or not record.is_file() or json.loads(record.read_text()) != stored:
            raise ValueError("release was not previously verified")
    return directory / "site", inventory, stored


def _context_for_digest(root, digest):
    from deploy.context import Context
    inventory = root / "releases" / digest / "inventory.json"
    _regular_retained_file(inventory)
    identity = json.loads(inventory.read_text())["identity"]
    return Context(identity["environmentId"], "retained", identity["sourceRevision"], identity["artifact"]["reference"], digest)


def _activate(root, settings, context):
    previous = _promote(root, settings, context)
    try:
        site, inventory, stored = _retained(root, context)
        result = verify_http(settings, context, site, inventory)
        _mark_verified(root, context, stored)
        return result
    except Exception:
        _restore(root, previous, context)
        if previous is not None:
            prior = _context_for_digest(root, previous)
            prior_site, prior_inventory, _ = _retained(root, prior, require_verified=True)
            verify_http(settings, prior, prior_site, prior_inventory)
        raise


def _promote(root, settings, context, select=True):
    previous = _pointer(root)
    if previous is not None:
        _retained(root, _context_for_digest(root, previous), require_verified=True)
    destination = root / "releases" / context.digest
    if not destination.exists():
        stage = Path(tempfile.mkdtemp(dir=root / ".staging", prefix="candidate-"))
        try:
            archive = _candidate_archive(settings, context, stage)
            inventory = inspect_extract(archive, context.digest, context.source_revision, stage / "site")
            _record(stage / "site" / "release.json", context.identity)
            directories = sorted(path.relative_to(stage / "site").as_posix() for path in (stage / "site").rglob("*") if path.is_dir())
            _record(stage / "inventory.json", {"identity": context.identity, "files": inventory, "directories": directories})
            for path in (stage / "site").rglob("*"):
                path.chmod(0o500 if path.is_dir() else 0o400)
            (stage / "site").chmod(0o500)
            archive.chmod(0o400)
            (stage / "inventory.json").chmod(0o400)
            os.replace(stage, destination)
        finally:
            if stage.exists():
                import shutil
                site = stage / "site"
                if site.exists():
                    for path in site.rglob("*"):
                        if path.is_dir():
                            path.chmod(0o700)
                    site.chmod(0o700)
                shutil.rmtree(stage)
    _retained(root, context)
    if select:
        _select(root, context.digest)
    return previous


def _mark_verified(root, context, stored):
    record = root / ".verified" / (context.digest + ".json")
    if not record.exists():
        _record(record, stored)
    elif json.loads(record.read_text()) != stored:
        raise ValueError("verification record changed")


def _restore(root, previous, context):
    if _pointer(root) != context.digest:
        raise ValueError("candidate pointer changed")
    if previous is None:
        (root / "current").unlink()
    else:
        _retained(root, _context_for_digest(root, previous), require_verified=True)
        _select(root, previous)


def _verify(root, settings, context):
    if _pointer(root) != context.digest:
        raise ValueError("requested release is not current")
    site, inventory, stored = _retained(root, context)
    result = verify_http(settings, context, site, inventory)
    _mark_verified(root, context, stored)
    return result


def _rollback(root, settings, context):
    previous = _pointer(root)
    site, inventory, _ = _retained(root, context, require_verified=True)
    if previous is not None and previous != context.digest:
        _retained(root, _context_for_digest(root, previous), require_verified=True)
    _select(root, context.digest)
    try:
        return verify_http(settings, context, site, inventory)
    except Exception:
        _restore(root, previous, context)
        if previous is not None:
            prior = _context_for_digest(root, previous)
            prior_site, prior_inventory, _ = _retained(root, prior, require_verified=True)
            verify_http(settings, prior, prior_site, prior_inventory)
        raise


def _remote_phase(root, settings, context, phase, previous):
    pending = root / ".pending.json"
    if phase.startswith("prepare-") and pending.exists():
        raise ValueError("remote release already pending")
    if phase == "prepare-activate":
        prior = _promote(root, settings, context, select=False)
    elif phase == "prepare-rollback":
        prior = _pointer(root)
        _retained(root, context, require_verified=True)
        if prior is not None and prior != context.digest:
            _retained(root, _context_for_digest(root, prior), require_verified=True)
    elif phase == "prepare-verify":
        if _pointer(root) != context.digest:
            raise ValueError("requested release is not current")
        _retained(root, context)
        prior = context.digest
    elif phase == "confirm":
        if json.loads(pending.read_text()) != {"digest": context.digest, "previous": previous}:
            raise ValueError("remote release proof is not pending")
        if _pointer(root) != context.digest:
            raise ValueError("candidate pointer changed")
        _, _, stored = _retained(root, context)
        _mark_verified(root, context, stored)
        pending.unlink()
        return {**context.identity, "healthy": True}
    elif phase == "abort":
        if json.loads(pending.read_text()) != {"digest": context.digest, "previous": previous}:
            raise ValueError("remote release proof is not pending")
        _restore(root, previous, context)
        pending.unlink()
        return {"restored": previous}
    else:
        raise ValueError("unsupported remote phase")
    result = {"previous": prior}
    if prior is not None and prior != context.digest:
        result["previousInventory"] = json.loads((root / "releases" / prior / "inventory.json").read_text())
        import base64
        result["previousArchive"] = base64.b64encode((root / "releases" / prior / "artifact.tar.gz").read_bytes()).decode("ascii")
    try:
        _record(pending, {"digest": context.digest, "previous": prior})
        if phase != "prepare-verify":
            _select(root, context.digest)
    except Exception:
        pending.unlink(missing_ok=True)
        raise
    return result


def run(action, context, settings, previous=None):
    if action not in ("activate", "prepare-activate") and not (settings.release_root / ".orbit-loom-root").is_file():
        raise ValueError("release root is not initialized")
    root = _prepare_root(settings, context)
    lock = os.open(root / ".writer.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if (root / ".pending.json").exists() and action not in ("confirm", "abort"):
            raise ValueError("remote release already pending")
        if action.startswith("prepare-") or action in ("confirm", "abort"):
            return _remote_phase(root, settings, context, action, previous)
        return {"activate": _activate, "verify": _verify, "rollback": _rollback}[action](root, settings, context)
    finally:
        os.close(lock)


def main():
    try:
        action = sys.argv[1]
        if action not in ("activate", "verify", "rollback"):
            raise ValueError("unsupported release action")
        context = load_context(os.environ)
        settings = load_settings(context, os.environ)
        if settings.ssh_target:
            from deploy.remote import run_remote
            result = run_remote(action, context, settings)
        else:
            result = run(action, context, settings)
        print(json.dumps(result, sort_keys=True, separators=(",", ":")))
    except Exception as error:
        print(f"release failed: {type(error).__name__}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

"""Archive boundary tests for REQ-013 and REQ-016."""

import gzip
import io
import json
import os
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from deploy import archive
from scripts import package as package_script

REVISION = "a" * 40


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.site = self.root / "site"
        (self.site / "assets").mkdir(parents=True)
        for name, value in {
            "index.html": b'<script src="./assets/app.js"></script>',
            "assets/app.js": b"console.log('test')",
            "wasm_exec.js": b"runtime",
            "transit.wasm": b"module",
            "source.json": json.dumps({"sourceRevision": REVISION}).encode(),
        }.items():
            (self.site / name).write_bytes(value)

    def package(self, name="site.tar.gz"):
        output = self.root / name
        digest = archive.package_site(self.site, output)
        return output, digest

    # Covers REQ-013, REQ-016.
    def test_normalization_and_admission_preserve_source_and_bytes(self):
        first, digest = self.package()
        for path in self.site.rglob("*"):
            path.touch()
        other = self.root / "other"
        other.mkdir()
        for path in sorted(self.site.rglob("*"), reverse=True):
            target = other / path.relative_to(self.site)
            if path.is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(path.read_bytes())
        previous = os.umask(0o077)
        try:
            second = self.root / "renamed.tar.gz"
            second_digest = archive.package_site(other, second)
        finally:
            os.umask(previous)
        self.assertEqual(first.read_bytes(), second.read_bytes())
        self.assertEqual(digest, second_digest)
        output = self.root / "staging" / "site"
        output.parent.mkdir()
        inventory = archive.inspect_extract(first, digest, REVISION, output)
        self.assertEqual(inventory["wasm_exec.js"], archive.sha256_file(output / "wasm_exec.js"))
        self.assertFalse((output / "release.json").exists())

    # Covers REQ-013, REQ-016.
    def test_invalid_source_or_symlink_never_publishes(self):
        (self.site / "source.json").write_text(json.dumps({"sourceRevision": "b" * 40}))
        output, digest = self.package()
        staging = self.root / "staging"
        staging.mkdir()
        with self.assertRaisesRegex(ValueError, "source revision"):
            archive.inspect_extract(output, digest, REVISION, staging / "site")
        (self.site / "link").symlink_to(self.root / "outside")
        with self.assertRaisesRegex(ValueError, "unsupported"):
            archive.package_site(self.site, self.root / "bad.tar.gz")
        self.assertFalse((self.root / "bad.tar.gz").exists())

    # Covers REQ-016.
    def test_wrong_digest_truncation_and_compressed_bound_refuse(self):
        output, digest = self.package()
        staging = self.root / "staging"
        staging.mkdir()
        with self.assertRaisesRegex(ValueError, "digest"):
            archive.inspect_extract(output, "0" * 64, REVISION, staging / "site")
        with patch.object(archive, "MAX_COMPRESSED", output.stat().st_size - 1):
            with self.assertRaisesRegex(ValueError, "size"):
                archive.inspect_extract(output, digest, REVISION, staging / "site")
        truncated = self.root / "truncated.tar.gz"
        truncated.write_bytes(output.read_bytes()[:-3])
        with self.assertRaises((EOFError, OSError)):
            archive.inspect_extract(truncated, archive.sha256_file(truncated), REVISION, staging / "site")

    def test_cache_copy_refuses_bytes_past_compressed_limit(self):
        source = self.root / "cache.tar.gz"
        source.write_bytes(b"12345")
        with patch.object(archive, "MAX_COMPRESSED", 4):
            with self.assertRaisesRegex(ValueError, "compressed"):
                archive.copy_verified_cache(source, self.root / "copy.tar.gz", archive.sha256_file(source))

    # Covers REQ-016: each finite limit accepts its exact boundary and refuses one over.
    def test_compressed_and_expanded_limits_are_inclusive(self):
        output, digest = self.package()
        size = output.stat().st_size
        expanded_size = len(gzip.decompress(output.read_bytes()))
        with patch.object(archive, "MAX_COMPRESSED", size), patch.object(archive, "MAX_TAR", expanded_size):
            staging = self.root / "equal"
            staging.mkdir()
            archive.inspect_extract(output, digest, REVISION, staging / "site")
        with patch.object(archive, "MAX_TAR", expanded_size - 1):
            staging = self.root / "over"
            staging.mkdir()
            with self.assertRaisesRegex(ValueError, "expanded"):
                archive.inspect_extract(output, digest, REVISION, staging / "site")

    # Covers REQ-016.
    def test_payload_and_member_limits_refuse_excess(self):
        output, digest = self.package()
        sizes = [path.stat().st_size for path in self.site.rglob("*") if path.is_file()]
        count = len(list(self.site.rglob("*")))
        with patch.object(archive, "MAX_FILE", max(sizes)), patch.object(archive, "MAX_PAYLOAD", sum(sizes)), patch.object(archive, "MAX_MEMBERS", count):
            staging = self.root / "equal-payload"
            staging.mkdir()
            archive.inspect_extract(output, digest, REVISION, staging / "site")
        with patch.object(archive, "MAX_FILE", 7):
            staging = self.root / "per-file"
            staging.mkdir()
            with self.assertRaisesRegex(ValueError, "payload"):
                archive.inspect_extract(output, digest, REVISION, staging / "site")
        with patch.object(archive, "MAX_MEMBERS", 1):
            staging = self.root / "members"
            staging.mkdir()
            with self.assertRaisesRegex(ValueError, "metadata"):
                archive.inspect_extract(output, digest, REVISION, staging / "site")
        with patch.object(archive, "MAX_PAYLOAD", sum(sizes) - 1):
            staging = self.root / "over-total"
            staging.mkdir()
            with self.assertRaisesRegex(ValueError, "payload"):
                archive.inspect_extract(output, digest, REVISION, staging / "site")

    # Covers REQ-016.
    def test_name_and_depth_boundaries(self):
        archive._safe_name("x" * 240)
        archive._safe_name("/".join(["x"] * 12))
        for name in ("x" * 241, "/".join(["x"] * 13)):
            with self.assertRaisesRegex(ValueError, "name"):
                archive._safe_name(name)

    # Covers REQ-016.
    def test_traversal_links_duplicates_and_conflicts_refuse(self):
        for names in [["../escape"], ["link"], ["hardlink"], ["device"], ["sparse"], ["index.html", "index.html"], ["A", "a"], ["assets", "assets/app.js"]]:
            with self.subTest(names=names):
                output = self.root / "hostile.tar.gz"
                with output.open("wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as zipped:
                    with tarfile.open(fileobj=zipped, mode="w|", format=tarfile.USTAR_FORMAT) as tar:
                        for name in names:
                            info = tarfile.TarInfo(name)
                            info.type = {"link": tarfile.SYMTYPE, "hardlink": tarfile.LNKTYPE, "device": tarfile.CHRTYPE, "sparse": tarfile.GNUTYPE_SPARSE}.get(name, tarfile.REGTYPE)
                            info.linkname = "../escape" if name in ("link", "hardlink") else ""
                            info.size = 0
                            tar.addfile(info, io.BytesIO())
                staging = self.root / "staging"
                staging.mkdir(exist_ok=True)
                with self.assertRaises(ValueError):
                    archive.inspect_extract(output, archive.sha256_file(output), REVISION, staging / "site")
                self.assertFalse((self.root / "escape").exists())
                if (staging / "site").exists():
                    import shutil
                    shutil.rmtree(staging / "site")

    # Covers REQ-016: extension metadata is refused after bounded expansion.
    def test_pax_metadata_is_refused(self):
        output = self.root / "pax.tar.gz"
        with output.open("wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as zipped:
            with tarfile.open(fileobj=zipped, mode="w|", format=tarfile.PAX_FORMAT) as tar:
                info = tarfile.TarInfo("index.html")
                info.pax_headers = {"comment": "x" * 1024}
                tar.addfile(info, io.BytesIO())
        staging = self.root / "pax-staging"
        staging.mkdir()
        with self.assertRaisesRegex(ValueError, "metadata"):
            archive.inspect_extract(output, archive.sha256_file(output), REVISION, staging / "site")


class PackageEntryTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / "dist").mkdir()
        (self.root / "dist" / "source.json").write_text(json.dumps({"sourceRevision": REVISION, "validated": True}))
        previous = Path.cwd()
        os.chdir(self.root)
        self.addCleanup(os.chdir, previous)

    def test_clean_matching_source_is_packaged(self):
        with patch.object(package_script, "git", side_effect=[REVISION, ""]), \
             patch.object(package_script, "package_site", return_value="digest") as packager, \
             patch("sys.argv", ["package.py"]):
            package_script.main()
        packager.assert_called_once_with("dist", Path(f"orbit-loom-{REVISION}.tar.gz"))

    def test_dirty_tracked_or_untracked_source_refuses_packaging(self):
        for status in (" M wasm/transit.go", "?? extra.txt"):
            with self.subTest(status=status), \
                 patch.object(package_script, "git", side_effect=[REVISION, status]), \
                 patch.object(package_script, "package_site") as packager, \
                 patch("sys.argv", ["package.py"]):
                with self.assertRaisesRegex(ValueError, "dirty"):
                    package_script.main()
                packager.assert_not_called()

    def test_built_revision_mismatch_refuses_packaging(self):
        (self.root / "dist" / "source.json").write_text(json.dumps({"sourceRevision": "b" * 40, "validated": True}))
        with patch.object(package_script, "git", side_effect=[REVISION, ""]), \
             patch.object(package_script, "package_site") as packager, \
             patch("sys.argv", ["package.py"]):
            with self.assertRaisesRegex(ValueError, "revision mismatch"):
                package_script.main()
            packager.assert_not_called()

    def test_unvalidated_source_refuses_packaging(self):
        (self.root / "dist" / "source.json").write_text(json.dumps({"sourceRevision": REVISION}))
        with patch.object(package_script, "git", side_effect=[REVISION, ""]), \
             patch.object(package_script, "package_site") as packager, \
             patch("sys.argv", ["package.py"]):
            with self.assertRaisesRegex(ValueError, "not validated"):
                package_script.main()
            packager.assert_not_called()


if __name__ == "__main__":
    unittest.main()

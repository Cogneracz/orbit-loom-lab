"""Operator and destination namespaces remain separate (REQ-015, REQ-020)."""

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from deploy.context import Context, load_settings


class SettingsTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.home = self.base / "home"
        self.home.mkdir()
        self.cache = self.base / "cache"
        self.cache.mkdir()
        self.config = self.home / ".config" / "orbit-loom" / "rivet" / "orbit-loom-lab:qa.json"
        self.config.parent.mkdir(parents=True)
        self.context = Context("orbit-loom-lab:qa", "fixture", "a" * 40,
                               "orbit-loom-" + "a" * 40 + ".tar.gz", "b" * 64)
        self.environ = {"HOME": str(self.home), "ORBIT_ARTIFACT_CACHE": str(self.cache),
                        "ORBIT_PUBLIC_URL": "http://127.0.0.1/exhibit/orbit/"}
        self.configure()

    def configure(self, **values):
        self.config.write_text(json.dumps({"sshTarget": "enrolled-host", **values}))
        self.config.chmod(0o600)

    def settings(self, root):
        return load_settings(self.context, {**self.environ, "ORBIT_RELEASE_ROOT": root})

    def test_remote_root_ignores_operator_filesystem(self):
        linked = self.base / "linked"
        linked.symlink_to(self.home, target_is_directory=True)
        occupied = self.base / "occupied"
        occupied.write_text("unrelated local file")
        roots = (linked / "app", self.home / "app", self.cache / "app", occupied,
                 self.base / "absent" / "app", Path.cwd())
        original_stat = Path.stat

        for root in roots:
            with self.subTest(root=root):
                def guarded_stat(path, *args, **kwargs):
                    if path == root or (path == linked):
                        self.fail("remote root was inspected on the operator")
                    return original_stat(path, *args, **kwargs)

                with patch.object(Path, "stat", guarded_stat):
                    settings = self.settings(str(root))
                self.assertEqual(str(settings.release_root), str(root))
                self.assertEqual(settings.ssh_target, "enrolled-host")

    def test_remote_root_rejects_noncanonical_spellings(self):
        roots = ("/", "relative/app", "//host/app", "/app/../other", "/app/./other",
                 "/app//other", "/app/", "/app\\other", "/app\x00other", "/app\nother",
                 "/app\x7fother", "/app\x85other", "", None, 42)
        for root in roots:
            with self.subTest(root=root), self.assertRaises(ValueError):
                self.settings(root)

    def test_supplied_invalid_alias_never_selects_local_mode(self):
        for alias in (None, "", 42, "-option", "user@host", "host:22", "host name", "a" * 129):
            with self.subTest(alias=alias):
                self.configure(sshTarget=alias)
                with self.assertRaisesRegex(ValueError, "SSH"):
                    self.settings(str(self.base / "app"))

    def test_local_root_retains_symlink_and_boundary_refusals(self):
        self.config.write_text("{}")
        linked = self.base / "linked"
        linked.symlink_to(self.home, target_is_directory=True)
        occupied = self.base / "occupied"
        occupied.mkdir()
        (occupied / "unrelated").write_text("keep")
        for root in (linked / "app", self.home / "app", self.cache / "app", Path.cwd(), occupied):
            with self.subTest(root=root), self.assertRaises(ValueError):
                self.settings(str(root))
        self.assertIsNone(self.settings(str(self.base / "app")).ssh_target)

    def test_remote_mode_retains_local_private_path_checks(self):
        root = str(self.base / "remote")
        self.config.chmod(0o666)
        with self.assertRaisesRegex(ValueError, "private configuration"):
            self.settings(root)
        self.config.chmod(0o600)
        link = self.base / "link"
        link.symlink_to(self.cache, target_is_directory=True)
        for variable in ("HOME", "ORBIT_ARTIFACT_CACHE"):
            with self.subTest(variable=variable), self.assertRaisesRegex(ValueError, "symlink"):
                load_settings(self.context, {**self.environ, variable: str(link), "ORBIT_RELEASE_ROOT": root})


if __name__ == "__main__":
    unittest.main()

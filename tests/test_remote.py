"""SSH transport tests for REQ-020."""

from dataclasses import replace
import json
import os
from pathlib import Path
import shlex
import struct
import subprocess
import sys
import unittest
from unittest.mock import patch

from deploy.context import load_context, load_settings
from deploy.remote import run_remote
from tests.test_deploy import DeployTests


class RemoteTests(unittest.TestCase):
    def setUp(self):
        self.fixture = DeployTests(methodName="test_qa_contract_and_verified_A_B_A_rollback")
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.environ, self.digest = self.fixture.identity("f" * 40)
        self.context = load_context(self.environ)
        self.settings = replace(load_settings(self.context, self.environ), ssh_target="enrolled-host")

    # Covers REQ-020.
    def test_fixed_ssh_options_and_destination_policy_activate(self):
        original_run = subprocess.run
        calls = []

        def local_ssh(command, **kwargs):
            calls.append((command, kwargs["input"]))
            frame = kwargs["input"]
            length = struct.unpack(">I", frame[:4])[0]
            header = json.loads(frame[4:4 + length])
            header["publicUrl"] = "http://127.0.0.1:1/exhibit/orbit/"
            encoded = json.dumps(header, separators=(",", ":")).encode()
            kwargs["input"] = struct.pack(">I", len(encoded)) + encoded + frame[4 + length:]
            python_command = shlex.split(command[-1])
            python_command[0] = sys.executable
            return original_run(python_command, **kwargs)

        with patch("deploy.remote.subprocess.run", side_effect=local_ssh):
            result = run_remote("activate", self.context, self.settings)
        self.assertTrue(result["healthy"])
        self.assertEqual(len(calls), 2)
        command, frame = calls[0]
        self.assertEqual(command[1:7], ["-o", "StrictHostKeyChecking=yes", "-o", "BatchMode=yes", "-o", "ForwardAgent=no"])
        self.assertEqual(command[7], "enrolled-host")
        self.assertNotIn(str(self.settings.release_root), command[-1])
        size = struct.unpack(">I", frame[:4])[0]
        header = json.loads(frame[4:4 + size])
        self.assertEqual(header["context"]["RIVET_ARTIFACT_DIGEST"], self.digest)
        self.assertEqual((self.settings.release_root / "current").readlink().as_posix(), f"releases/{self.digest}/site")

    # Covers REQ-020.
    def test_unsafe_alias_and_wrong_local_digest_never_invoke_ssh(self):
        with patch("deploy.remote.subprocess.run") as call:
            with self.assertRaisesRegex(ValueError, "alias"):
                run_remote("activate", self.context, replace(self.settings, ssh_target="user@host"))
            (self.settings.artifact_cache / (self.digest + ".tar.gz")).write_bytes(b"corrupt")
            with self.assertRaisesRegex(ValueError, "digest"):
                run_remote("activate", self.context, self.settings)
            call.assert_not_called()

    # Covers REQ-020.
    def test_destination_rejects_truncated_frame(self):
        bootstrap = Path("deploy/bootstrap.py").read_text()
        completed = subprocess.run([sys.executable, "-c", bootstrap], input=b"\x00\x00\x00\x01", capture_output=True)
        self.assertNotEqual(completed.returncode, 0)
        self.assertFalse((self.settings.release_root / "current").exists())

    # Covers REQ-020: destination checks the complete digest independently.
    def test_destination_rejects_tampered_artifact_frame(self):
        frames = []

        def capture(command, **kwargs):
            frames.append(kwargs["input"])
            return subprocess.CompletedProcess(command, 1, b"", b"rejected")

        with patch("deploy.remote.subprocess.run", side_effect=capture):
            with self.assertRaisesRegex(ValueError, "remote release"):
                run_remote("activate", self.context, self.settings)
        frame = frames[0][:-1] + bytes([frames[0][-1] ^ 1])
        bootstrap = Path("deploy/bootstrap.py").read_text()
        completed = subprocess.run([sys.executable, "-c", bootstrap], input=frame, capture_output=True)
        self.assertNotEqual(completed.returncode, 0)
        self.assertFalse((self.settings.release_root / "current").exists())

    # Covers REQ-016, REQ-020: observe attempted writes even if failure cleanup removes them.
    def test_staging_symlink_refuses_before_outside_write(self):
        root = self.settings.release_root
        root.mkdir(mode=0o700)
        (root / ".orbit-loom-root").write_text(self.context.environment_id + "\n")
        outside = self.fixture.base / "outside"
        outside.mkdir()
        (outside / "keep").write_bytes(b"unchanged")
        (root / ".staging").symlink_to(outside, target_is_directory=True)
        original_run = subprocess.run
        results = []

        def local_ssh(command, **kwargs):
            python_command = shlex.split(command[-1])
            audit = (
                "import sys\nfrom pathlib import Path\n"
                f"outside = Path({str(outside)!r})\n"
                "def audit(event, args):\n"
                "    if event == 'os.mkdir' and Path(args[0]).resolve().is_relative_to(outside):\n"
                "        print('outside-write', file=sys.stderr)\n"
                "sys.addaudithook(audit)\n"
            )
            result = original_run([sys.executable, "-c", audit + python_command[-1]], **kwargs)
            results.append(result)
            return result

        with patch("deploy.remote.subprocess.run", side_effect=local_ssh):
            with self.assertRaisesRegex(ValueError, "remote release"):
                run_remote("activate", self.context, self.settings)
        self.assertEqual(len(results), 1)
        self.assertNotEqual(results[0].returncode, 0)
        self.assertEqual(results[0].stdout, b"")
        self.assertNotIn(b"outside-write", results[0].stderr)
        self.assertEqual(list(outside.iterdir()), [outside / "keep"])
        self.assertEqual((outside / "keep").read_bytes(), b"unchanged")
        self.assertFalse((root / "current").is_symlink())
        self.assertFalse((root / ".pending.json").exists())

    # Covers REQ-016, REQ-020: existing staging must be private before transport writes.
    def test_staging_with_group_or_other_permissions_refuses(self):
        root = self.settings.release_root
        root.mkdir(mode=0o700)
        (root / ".orbit-loom-root").write_text(self.context.environment_id + "\n")
        staging = root / ".staging"
        staging.mkdir(mode=0o700)
        original_run = subprocess.run
        results = []

        def local_ssh(command, **kwargs):
            python_command = shlex.split(command[-1])
            audit = (
                "import sys\n"
                "def audit(event, args):\n"
                "    if event == 'tempfile.mkdtemp':\n"
                "        print('transport-write', file=sys.stderr)\n"
                "sys.addaudithook(audit)\n"
            )
            result = original_run([sys.executable, "-c", audit + python_command[-1]], **kwargs)
            results.append(result)
            return result

        for mode in (0o750, 0o707):
            with self.subTest(mode=oct(mode)):
                staging.chmod(mode)
                with patch("deploy.remote.subprocess.run", side_effect=local_ssh):
                    with self.assertRaisesRegex(ValueError, "remote release"):
                        run_remote("activate", self.context, self.settings)
                self.assertEqual(results[-1].stdout, b"")
                self.assertNotIn(b"transport-write", results[-1].stderr)
                self.assertEqual(list(staging.iterdir()), [])
                self.assertFalse((root / "current").is_symlink())
                self.assertFalse((root / ".pending.json").exists())

    # Covers REQ-020: remote rollback selects only a previously verified release.
    def test_remote_verified_rollback(self):
        original_run = subprocess.run

        def local_ssh(command, **kwargs):
            python_command = shlex.split(command[-1])
            python_command[0] = sys.executable
            return original_run(python_command, **kwargs)

        second_env, second_digest = self.fixture.identity("e" * 40)
        second_context = load_context(second_env)
        second_settings = replace(load_settings(second_context, second_env), ssh_target="enrolled-host")
        with patch("deploy.remote.subprocess.run", side_effect=local_ssh):
            run_remote("activate", self.context, self.settings)
            run_remote("activate", second_context, second_settings)
            result = run_remote("rollback", self.context, self.settings)
        self.assertTrue(result["healthy"])
        self.assertEqual((self.settings.release_root / "current").readlink().parts[1], self.digest)
        self.assertTrue((self.settings.release_root / ".verified" / (second_digest + ".json")).is_file())

    # Covers REQ-019, REQ-020: destination refusal leaves current and eligibility unchanged.
    def test_remote_rollback_refuses_unverified_target(self):
        first_env, current = self.fixture.verified_pair()
        target = load_context(first_env)
        settings = replace(load_settings(target, first_env), ssh_target="enrolled-host")
        record = settings.release_root / ".verified" / (target.digest + ".json")
        record.unlink()
        original_run = subprocess.run

        def local_ssh(command, **kwargs):
            python_command = shlex.split(command[-1])
            python_command[0] = sys.executable
            return original_run(python_command, **kwargs)

        self.fixture.handler.requests.clear()
        with patch("deploy.remote.subprocess.run", side_effect=local_ssh):
            with self.assertRaisesRegex(ValueError, "remote release"):
                run_remote("rollback", target, settings)
        self.assertEqual((settings.release_root / "current").readlink().parts[1], current)
        self.assertFalse(record.exists())
        self.assertFalse((settings.release_root / ".pending.json").exists())
        self.assertEqual(self.fixture.handler.requests, [])

    # Covers REQ-019, REQ-020: rollback failure restores and rechecks B from the operator.
    def test_remote_rollback_http_failure_restores_and_reverifies_current(self):
        first_env, current = self.fixture.verified_pair()
        target = load_context(first_env)
        settings = replace(load_settings(target, first_env), ssh_target="enrolled-host")
        original_run = subprocess.run

        def local_ssh(command, **kwargs):
            python_command = shlex.split(command[-1])
            python_command[0] = sys.executable
            return original_run(python_command, **kwargs)

        self.fixture.handler.bad_digest = target.digest
        self.fixture.handler.corrupt_file = "index.html"
        self.fixture.handler.requests.clear()
        with patch("deploy.remote.subprocess.run", side_effect=local_ssh):
            with self.assertRaisesRegex(ValueError, "HTTP response"):
                run_remote("rollback", target, settings)
        self.assertEqual((settings.release_root / "current").readlink().parts[1], current)
        self.assertFalse((settings.release_root / ".pending.json").exists())
        self.assertIn((target.digest, "index.html"), self.fixture.handler.requests)
        self.assertEqual({name for digest, name in self.fixture.handler.requests if digest == current},
                         {"release.json", "", "index.html", "assets/app.js", "source.json", "wasm_exec.js", "transit.wasm"})
        self.assertEqual(self.fixture.handler.requests.count((current, "release.json")), 2)

    # Covers REQ-017, REQ-018, REQ-019, REQ-020: failed operator proof never certifies B.
    def test_operator_http_failure_restores_verified_previous(self):
        original_run = subprocess.run

        def local_ssh(command, **kwargs):
            python_command = shlex.split(command[-1])
            python_command[0] = sys.executable
            return original_run(python_command, **kwargs)

        second_env, second_digest = self.fixture.identity("e" * 40)
        second = load_context(second_env)
        second_settings = replace(load_settings(second, second_env), ssh_target="enrolled-host")
        with patch("deploy.remote.subprocess.run", side_effect=local_ssh):
            run_remote("activate", self.context, self.settings)
            self.fixture.handler.bad_digest = second_digest
            self.fixture.handler.corrupt_file = "index.html"
            with self.assertRaises(ValueError):
                run_remote("activate", second, second_settings)
        self.assertEqual((self.settings.release_root / "current").readlink().parts[1], self.digest)
        self.assertFalse((self.settings.release_root / ".verified" / (second_digest + ".json")).exists())
        self.assertFalse((self.settings.release_root / ".pending.json").exists())

    # Covers REQ-020.
    def test_destination_rejects_oversized_header(self):
        bootstrap = Path("deploy/bootstrap.py").read_text()
        completed = subprocess.run([sys.executable, "-c", bootstrap], input=struct.pack(">I", 8193), capture_output=True)
        self.assertNotEqual(completed.returncode, 0)
        self.assertFalse((self.settings.release_root / "current").exists())

    def test_fifo_cache_refuses_all_remote_actions_before_ssh(self):
        entry = self.settings.artifact_cache / (self.digest + ".tar.gz")
        entry.unlink()
        os.mkfifo(entry)
        with patch("deploy.remote.subprocess.run") as ssh:
            for action in ("activate", "verify", "rollback"):
                with self.subTest(action=action):
                    with self.assertRaisesRegex(ValueError, "regular file"):
                        run_remote(action, self.context, self.settings)
            ssh.assert_not_called()


def load_tests(loader, tests, pattern):
    return loader.loadTestsFromTestCase(RemoteTests)


if __name__ == "__main__":
    unittest.main()

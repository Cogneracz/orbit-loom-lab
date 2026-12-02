"""SSH transport tests for REQ-020."""

from dataclasses import replace
import json
from pathlib import Path
import shlex
import struct
import subprocess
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
            python_command[0] = "python3.12"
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
        completed = subprocess.run(["python3.12", "-c", bootstrap], input=b"\x00\x00\x00\x01", capture_output=True)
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
        completed = subprocess.run(["python3.12", "-c", bootstrap], input=frame, capture_output=True)
        self.assertNotEqual(completed.returncode, 0)
        self.assertFalse((self.settings.release_root / "current").exists())

    # Covers REQ-020: remote rollback selects only a previously verified release.
    def test_remote_verified_rollback(self):
        original_run = subprocess.run

        def local_ssh(command, **kwargs):
            python_command = shlex.split(command[-1])
            python_command[0] = "python3.12"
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

    # Covers REQ-017, REQ-018, REQ-019, REQ-020: failed operator proof never certifies B.
    def test_operator_http_failure_restores_verified_previous(self):
        original_run = subprocess.run

        def local_ssh(command, **kwargs):
            python_command = shlex.split(command[-1])
            python_command[0] = "python3.12"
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
        completed = subprocess.run(["python3.12", "-c", bootstrap], input=struct.pack(">I", 8193), capture_output=True)
        self.assertNotEqual(completed.returncode, 0)
        self.assertFalse((self.settings.release_root / "current").exists())


def load_tests(loader, tests, pattern):
    return loader.loadTestsFromTestCase(RemoteTests)


if __name__ == "__main__":
    unittest.main()

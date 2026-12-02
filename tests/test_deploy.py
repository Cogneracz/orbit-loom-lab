"""Local release integration for REQ-014 through REQ-019 and REQ-021."""

from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

from deploy.archive import package_site
from deploy.context import load_context, load_settings
from deploy.release import run
from tests.deploy_fixture import SiteHandler


class DeployTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name).resolve()
        self.root = self.base / "release"
        self.cache = self.base / "cache"
        self.cache.mkdir()
        self.home = self.base / "home"
        self.home.mkdir()
        handler = type("FixtureHandler", (SiteHandler,), {"site_root": self.root, "requests": [], "entry_urls": []})
        self.handler = handler
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.url = f"http://127.0.0.1:{self.server.server_port}/exhibit/orbit/"

    def identity(self, revision, extra_name=None):
        site = self.base / ("site-" + revision[0])
        (site / "assets").mkdir(parents=True)
        (site / "index.html").write_text('<script src="./assets/app.js"></script>')
        (site / "assets/app.js").write_text("app=" + revision)
        (site / "source.json").write_text(json.dumps({"sourceRevision": revision}))
        (site / "wasm_exec.js").write_bytes(b"runtime")
        (site / "transit.wasm").write_bytes(b"wasm")
        if extra_name:
            (site / extra_name).write_bytes(b"extra")
        temporary = self.base / (revision + ".tar.gz")
        digest = package_site(site, temporary)
        temporary.rename(self.cache / (digest + ".tar.gz"))
        environ = {
            "HOME": str(self.home),
            "RIVET_ENVIRONMENT_ID": "orbit-loom-lab:qa",
            "RIVET_DEPLOYMENT_ID": "fixture",
            "RIVET_SOURCE_REVISION": revision,
            "RIVET_ARTIFACT_KIND": "file",
            "RIVET_ARTIFACT_REFERENCE": f"orbit-loom-{revision}.tar.gz",
            "RIVET_ARTIFACT_DIGEST": "sha256:" + digest,
            "ORBIT_RELEASE_ROOT": str(self.root),
            "ORBIT_ARTIFACT_CACHE": str(self.cache),
            "ORBIT_PUBLIC_URL": self.url,
        }
        return environ, digest

    def verified_pair(self):
        first_env, _ = self.identity("a" * 40)
        first = load_context(first_env)
        run("activate", first, load_settings(first, first_env))
        second_env, second_digest = self.identity("b" * 40)
        second = load_context(second_env)
        run("activate", second, load_settings(second, second_env))
        return first_env, second_digest

    def assert_retained_fifo_refused(self, action, environ, path, current):
        from deploy import release
        context = load_context(environ)
        records = {record.name: record.read_bytes() for record in (self.root / ".verified").iterdir()}
        original_mode = path.parent.stat().st_mode & 0o777
        saved = path.with_name(path.name + ".saved")
        path.parent.chmod(0o700)
        path.rename(saved)
        os.mkfifo(path)
        read_text = Path.read_text
        hash_file = release.sha256_file

        def guarded_read(file, *args, **kwargs):
            if file == path:
                raise AssertionError("attempted to read a FIFO")
            return read_text(file, *args, **kwargs)

        def guarded_hash(file):
            if file == path:
                raise AssertionError("attempted to hash a FIFO")
            return hash_file(file)

        try:
            with patch.object(Path, "read_text", guarded_read), patch("deploy.release.sha256_file", guarded_hash):
                with self.assertRaisesRegex(ValueError, "non-regular file"):
                    run(action, context, load_settings(context, environ))
            self.assertEqual((self.root / "current").readlink().parts[1], current)
            self.assertEqual({record.name: record.read_bytes() for record in (self.root / ".verified").iterdir()}, records)
        finally:
            path.unlink()
            saved.rename(path)
            path.parent.chmod(original_mode)

    def test_activation_refuses_retained_fifo_controls(self):
        _, current = self.verified_pair()
        candidate_env, candidate_digest = self.identity("c" * 40)
        retained = self.root / "releases" / current
        for name in ("artifact.tar.gz", "inventory.json", "site/release.json"):
            with self.subTest(name=name):
                self.assert_retained_fifo_refused("activate", candidate_env, retained / name, current)
                self.assertFalse((self.root / ".verified" / (candidate_digest + ".json")).exists())

    def test_rollback_refuses_retained_fifo_controls(self):
        first_env, current = self.verified_pair()
        retained = self.root / "releases" / load_context(first_env).digest
        for name in ("artifact.tar.gz", "inventory.json", "site/release.json"):
            with self.subTest(name=name):
                self.assert_retained_fifo_refused("rollback", first_env, retained / name, current)

    # Covers REQ-014, REQ-015, REQ-017, REQ-018, REQ-019.
    def test_qa_contract_and_verified_A_B_A_rollback(self):
        contract = json.loads(Path("deploy/rivet.json").read_text())
        self.assertEqual(set(contract), {"schemaVersion", "environments"})
        self.assertEqual(contract["schemaVersion"], "rivet.deploy.v1")
        for name, server in (("qa", "orbit-loom-qa"), ("staging", "orbit-loom-stage")):
            profile = contract["environments"][name]
            self.assertEqual(profile["server"], server)
            self.assertEqual(profile["artifactKind"], "file")
            self.assertEqual(profile["migration"], "none")
            for action in ("deploy", "verify", "rollback"):
                self.assertEqual(profile[action], {"path": f"deploy/{'activate' if action == 'deploy' else action}.sh", "args": []})
            self.assertEqual(profile["passEnvironment"], ["ORBIT_RELEASE_ROOT", "ORBIT_ARTIFACT_CACHE", "ORBIT_PUBLIC_URL"])
            self.assertEqual(profile["temper"], {"projectId": "LYd1u83oV7BB", "profile": "release", "requiredCriteria": ["orbit-route"], "postDeploy": False})
        first_env, first_digest = self.identity("a" * 40)
        first = load_context(first_env)
        settings = load_settings(first, first_env)
        self.assertTrue(run("activate", first, settings)["healthy"])
        self.assertIn("/exhibit/orbit/", self.handler.entry_urls)
        self.assertEqual(run("verify", first, settings)["artifact"]["digest"], "sha256:" + first_digest)
        second_env, second_digest = self.identity("b" * 40)
        second = load_context(second_env)
        self.assertTrue(run("activate", second, load_settings(second, second_env))["healthy"])
        self.assertEqual((self.root / "current").readlink().as_posix(), f"releases/{second_digest}/site")
        self.assertTrue(run("rollback", first, settings)["healthy"])
        self.assertEqual((self.root / "current").readlink().as_posix(), f"releases/{first_digest}/site")

    # Covers REQ-019: rollback never rebuilds or extracts a missing retained target.
    def test_rollback_refuses_missing_target(self):
        first_env, current = self.verified_pair()
        target = load_context({**first_env, "RIVET_ARTIFACT_DIGEST": "0" * 64})
        with self.assertRaisesRegex(ValueError, "not retained"):
            run("rollback", target, load_settings(target, first_env))
        self.assertEqual((self.root / "current").readlink().parts[1], current)
        self.assertFalse((self.root / "releases" / target.digest).exists())
        self.assertFalse((self.root / ".verified" / (target.digest + ".json")).exists())

    # Covers REQ-019: retained bytes alone do not grant rollback eligibility.
    def test_rollback_refuses_unverified_target(self):
        first_env, current = self.verified_pair()
        target = load_context(first_env)
        record = self.root / ".verified" / (target.digest + ".json")
        record.unlink()
        with self.assertRaisesRegex(ValueError, "not previously verified"):
            run("rollback", target, load_settings(target, first_env))
        self.assertEqual((self.root / "current").readlink().parts[1], current)
        self.assertFalse(record.exists())

    # Covers REQ-019: a foreign retained identity cannot replace the current release.
    def test_rollback_refuses_foreign_target(self):
        first_env, current = self.verified_pair()
        target = load_context(first_env)
        inventory = self.root / "releases" / target.digest / "inventory.json"
        foreign = json.loads(inventory.read_text())
        foreign["identity"]["environmentId"] = "orbit-loom-lab:staging"
        inventory.chmod(0o600)
        inventory.write_text(json.dumps(foreign))
        inventory.chmod(0o400)
        with self.assertRaisesRegex(ValueError, "identity mismatch"):
            run("rollback", target, load_settings(target, first_env))
        self.assertEqual((self.root / "current").readlink().parts[1], current)

    # Covers REQ-019: rollback rehashes both the retained archive and site content.
    def test_rollback_refuses_modified_target(self):
        first_env, current = self.verified_pair()
        target = load_context(first_env)
        directory = self.root / "releases" / target.digest
        for name, message in (("artifact.tar.gz", "archive changed"), ("site/assets/app.js", "file changed")):
            with self.subTest(name=name):
                path = directory / name
                original = path.read_bytes()
                path.chmod(0o600)
                path.write_bytes(b"changed")
                path.chmod(0o400)
                try:
                    with self.assertRaisesRegex(ValueError, message):
                        run("rollback", target, load_settings(target, first_env))
                    self.assertEqual((self.root / "current").readlink().parts[1], current)
                finally:
                    path.chmod(0o600)
                    path.write_bytes(original)
                    path.chmod(0o400)

    # Covers REQ-019: failed rollback emits no healthy result and reverifies its predecessor.
    def test_failed_rollback_restores_and_reverifies_current(self):
        first_env, current = self.verified_pair()
        target = load_context(first_env)
        self.handler.bad_digest = target.digest
        self.handler.corrupt_file = "index.html"
        self.handler.requests.clear()
        result = subprocess.run(["deploy/rollback.sh"], env={**os.environ, **first_env}, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertIn("release failed:", result.stderr)
        self.assertEqual((self.root / "current").readlink().parts[1], current)
        self.assertIn((target.digest, "index.html"), self.handler.requests)
        self.assertEqual({name for digest, name in self.handler.requests if digest == current},
                         {"release.json", "", "index.html", "assets/app.js", "source.json", "wasm_exec.js", "transit.wasm"})
        self.assertEqual(self.handler.requests.count((current, "release.json")), 2)

    # Covers REQ-018: admitted filenames cannot redirect HTTP verification away from the public subpath.
    def test_colon_filename_stays_within_application_url(self):
        environ, digest = self.identity("7" * 40, "https:extra.js")
        context = load_context(environ)
        self.assertTrue(run("activate", context, load_settings(context, environ))["healthy"])
        self.assertEqual((self.root / "current").readlink().parts[1], digest)

    # Covers REQ-015.
    def test_private_configuration_and_unsafe_identity(self):
        environ, digest = self.identity("c" * 40)
        config = self.home / ".config" / "orbit-loom" / "rivet"
        config.mkdir(parents=True)
        (config / "orbit-loom-lab:qa.json").write_text(json.dumps({
            "releaseRoot": str(self.root), "artifactCache": str(self.cache), "publicUrl": self.url
        }))
        (config / "orbit-loom-lab:qa.json").chmod(0o600)
        for key in ("ORBIT_RELEASE_ROOT", "ORBIT_ARTIFACT_CACHE", "ORBIT_PUBLIC_URL"):
            del environ[key]
        context = load_context(environ)
        self.assertEqual(load_settings(context, environ).artifact_cache, self.cache)
        environ["ORBIT_RELEASE_ROOT"] = str(self.root)
        self.assertEqual(load_settings(context, environ).release_root, self.root)
        environ["RIVET_ENVIRONMENT_ID"] = "orbit-loom-lab:../qa"
        with self.assertRaisesRegex(ValueError, "environment"):
            load_context(environ)
        environ["RIVET_ENVIRONMENT_ID"] = "orbit-loom-lab:qa"
        environ["RIVET_ARTIFACT_DIGEST"] = digest
        self.assertEqual(load_context(environ).digest, digest)
        for key, value in (("RIVET_ARTIFACT_KIND", "other"), ("RIVET_ARTIFACT_REFERENCE", "wrong.tar.gz"), ("RIVET_SOURCE_REVISION", "bad")):
            invalid = {**environ, key: value}
            with self.assertRaises(ValueError):
                load_context(invalid)
        private_file = config / "orbit-loom-lab:qa.json"
        private_file.chmod(0o666)
        with self.assertRaisesRegex(ValueError, "private configuration"):
            load_settings(context, environ)

    # Covers REQ-016, REQ-017, REQ-018, REQ-019.
    def test_corrupt_candidate_and_retained_mutation_never_become_eligible(self):
        first_env, first_digest = self.identity("d" * 40)
        first = load_context(first_env)
        settings = load_settings(first, first_env)
        run("activate", first, settings)
        second_env, second_digest = self.identity("e" * 40)
        (self.cache / (second_digest + ".tar.gz")).write_bytes(b"corrupt")
        second = load_context(second_env)
        with self.assertRaisesRegex(ValueError, "digest"):
            run("activate", second, load_settings(second, second_env))
        self.assertEqual((self.root / "current").readlink().as_posix(), f"releases/{first_digest}/site")
        self.assertFalse((self.root / ".verified" / (second_digest + ".json")).exists())
        self.assertEqual(list((self.root / ".staging").iterdir()), [])
        (self.root / "releases" / first_digest / "site" / "assets" / "app.js").chmod(0o600)
        (self.root / "releases" / first_digest / "site" / "assets" / "app.js").write_text("changed")
        with self.assertRaisesRegex(ValueError, "changed"):
            run("verify", first, settings)

    # Covers REQ-017, REQ-018, REQ-019.
    def test_failed_first_deploy_removes_only_candidate_pointer(self):
        environ, digest = self.identity("1" * 40)
        context = load_context(environ)
        self.handler.bad_digest = digest
        self.handler.corrupt_file = "index.html"
        with self.assertRaisesRegex(ValueError, "HTTP response"):
            run("activate", context, load_settings(context, environ))
        self.assertFalse((self.root / "current").is_symlink())
        self.assertFalse((self.root / ".verified" / (digest + ".json")).exists())

    # Covers REQ-017, REQ-018, REQ-019.
    def test_stale_or_wrong_mime_candidate_restores_verified_previous(self):
        first_env, first_digest = self.identity("2" * 40)
        first = load_context(first_env)
        run("activate", first, load_settings(first, first_env))
        second_env, second_digest = self.identity("3" * 40)
        second = load_context(second_env)
        self.handler.bad_digest = second_digest
        self.handler.wrong_mime = "transit.wasm"
        with self.assertRaisesRegex(ValueError, "asset"):
            run("activate", second, load_settings(second, second_env))
        self.assertEqual((self.root / "current").readlink().as_posix(), f"releases/{first_digest}/site")
        self.assertFalse((self.root / ".verified" / (second_digest + ".json")).exists())
        self.handler.wrong_mime = None
        self.handler.redirect_file = "release.json"
        with self.assertRaises(Exception):
            run("activate", second, load_settings(second, second_env))
        self.assertEqual((self.root / "current").readlink().as_posix(), f"releases/{first_digest}/site")

    # Covers REQ-014, REQ-018: executable entrypoints emit only strict runtime JSON.
    def test_shell_activation_and_verification_print_strict_json(self):
        environ, digest = self.identity("4" * 40)
        for action in ("activate", "verify"):
            result = subprocess.run([f"deploy/{action}.sh"], env={**os.environ, **environ}, capture_output=True, text=True, check=True)
            value = json.loads(result.stdout)
            self.assertEqual(set(value), {"schemaVersion", "environmentId", "sourceRevision", "artifact", "healthy"})
            self.assertEqual(value["artifact"]["digest"], "sha256:" + digest)
            self.assertEqual(value["healthy"], True)
            self.assertEqual(result.stderr, "")

    # Covers REQ-017, REQ-018, REQ-019: wrappers choose Python 3.12 after an older default.
    def test_shell_actions_use_available_python_312(self):
        environ, digest = self.identity("8" * 40)
        bin_directory = self.base / "bin"
        bin_directory.mkdir()
        (bin_directory / "python3").write_text("#!/bin/sh\nexit 1\n")
        (bin_directory / "python3").chmod(0o700)
        (bin_directory / "python3.12").symlink_to(sys.executable)
        environment = {**os.environ, **environ, "PATH": f"{bin_directory}:/usr/bin:/bin"}
        for action in ("activate", "verify", "rollback"):
            result = subprocess.run([f"deploy/{action}.sh"], env=environment, capture_output=True, text=True, check=True)
            self.assertEqual(json.loads(result.stdout)["artifact"]["digest"], "sha256:" + digest)

    # Covers REQ-015, REQ-017, REQ-019.
    def test_foreign_root_and_pointer_replace_failure_refuse(self):
        environ, digest = self.identity("5" * 40)
        context = load_context(environ)
        settings = load_settings(context, environ)
        self.root.mkdir()
        (self.root / ".orbit-loom-root").write_text("foreign\n")
        with self.assertRaisesRegex(ValueError, "foreign"):
            run("activate", context, settings)
        (self.root / ".orbit-loom-root").write_text("orbit-loom-lab:qa\n")
        import os as system_os
        original_replace = system_os.replace

        def fail_pointer(source, destination):
            if Path(destination) == self.root / "current":
                raise OSError("atomic replacement failed")
            return original_replace(source, destination)

        with patch("deploy.release.os.replace", side_effect=fail_pointer):
            with self.assertRaisesRegex(OSError, "atomic replacement"):
                run("activate", context, settings)
        self.assertFalse((self.root / "current").is_symlink())
        self.assertFalse((self.root / ".verified" / (digest + ".json")).exists())

    def test_failed_candidate_rename_cleans_read_only_staging(self):
        first_env, first_digest = self.identity("a" * 40)
        first = load_context(first_env)
        run("activate", first, load_settings(first, first_env))
        second_env, second_digest = self.identity("b" * 40)
        second = load_context(second_env)
        original_replace = os.replace

        def fail_candidate(source, destination):
            if Path(destination) == self.root / "releases" / second_digest:
                raise OSError("candidate replacement failed")
            return original_replace(source, destination)

        try:
            (self.root / "releases").chmod(0o500)
            with patch("deploy.release.os.replace", side_effect=fail_candidate):
                with self.assertRaisesRegex(OSError, "candidate replacement failed"):
                    run("activate", second, load_settings(second, second_env))
            self.assertEqual(list((self.root / ".staging").iterdir()), [])
            self.assertEqual((self.root / "current").readlink().parts[1], first_digest)
        finally:
            (self.root / "releases").chmod(0o700)

    # Covers REQ-017, REQ-018.
    def test_writer_and_unreachable_http_refuse_healthy_result(self):
        environ, digest = self.identity("6" * 40)
        context = load_context(environ)
        settings = load_settings(context, environ)
        run("activate", context, settings)
        with patch("deploy.release.fcntl.flock", side_effect=BlockingIOError):
            with self.assertRaises(BlockingIOError):
                run("verify", context, settings)
        from dataclasses import replace
        with self.assertRaises(Exception):
            run("verify", context, replace(settings, public_url="http://127.0.0.1:1/exhibit/orbit/"))
        self.assertEqual((self.root / "current").readlink().parts[1], digest)

    def test_missing_entry_refuses_activation_and_restores_verified_release(self):
        first_env, first_digest = self.identity("a" * 40)
        first = load_context(first_env)
        run("activate", first, load_settings(first, first_env))
        second_env, second_digest = self.identity("b" * 40)
        second = load_context(second_env)
        self.handler.missing_entry_digest = second_digest
        with self.assertRaisesRegex(ValueError, "HTTP status"):
            run("activate", second, load_settings(second, second_env))
        self.assertEqual((self.root / "current").readlink().parts[1], first_digest)
        self.assertFalse((self.root / ".verified" / (second_digest + ".json")).exists())

    def test_stale_entry_refuses_live_verification(self):
        environ, digest = self.identity("a" * 40)
        context = load_context(environ)
        settings = load_settings(context, environ)
        run("activate", context, settings)
        self.handler.stale_entry_digest = digest
        with self.assertRaisesRegex(ValueError, "served entry"):
            run("verify", context, settings)

    def test_configured_entry_without_slash_is_checked_exactly(self):
        environ, _ = self.identity("a" * 40)
        context = load_context(environ)
        settings = load_settings(context, environ)
        run("activate", context, settings)
        from dataclasses import replace
        with self.assertRaisesRegex(ValueError, "HTTP status"):
            run("verify", context, replace(settings, public_url=self.url.rstrip("/")))

    def test_post_selection_read_failure_restores_verified_release(self):
        first_env, first_digest = self.identity("a" * 40)
        first = load_context(first_env)
        run("activate", first, load_settings(first, first_env))
        second_env, second_digest = self.identity("b" * 40)
        second = load_context(second_env)
        from deploy import release
        original = release._retained

        def fail_selected(root, context, *args, **kwargs):
            if context.digest == second_digest and release._pointer(root) == second_digest:
                raise OSError("retained read failed")
            return original(root, context, *args, **kwargs)

        with patch("deploy.release._retained", side_effect=fail_selected):
            with self.assertRaisesRegex(OSError, "retained read failed"):
                run("activate", second, load_settings(second, second_env))
        self.assertEqual((self.root / "current").readlink().parts[1], first_digest)
        self.assertFalse((self.root / ".verified" / (second_digest + ".json")).exists())

    def test_failed_verified_record_write_allows_retry(self):
        environ, digest = self.identity("a" * 40)
        context = load_context(environ)
        settings = load_settings(context, environ)
        from deploy import release
        original = release.json.dump

        def fail_verified(value, output, *args, **kwargs):
            if "files" in value and "directories" in value:
                output.write("{")
                raise OSError("record write failed")
            return original(value, output, *args, **kwargs)

        with patch("deploy.release.json.dump", side_effect=fail_verified):
            with self.assertRaisesRegex(OSError, "record write failed"):
                run("activate", context, settings)
        self.assertFalse((self.root / ".verified" / (digest + ".json")).exists())
        self.assertEqual(list((self.root / ".verified").iterdir()), [])
        self.assertTrue(run("activate", context, settings)["healthy"])

    def test_fifo_cache_entry_refuses_before_activation(self):
        environ, digest = self.identity("a" * 40)
        entry = self.cache / (digest + ".tar.gz")
        entry.unlink()
        os.mkfifo(entry)
        context = load_context(environ)
        with self.assertRaisesRegex(ValueError, "regular file"):
            run("activate", context, load_settings(context, environ))
        self.assertFalse((self.root / "current").exists())

    def test_remote_prepare_read_failure_keeps_verified_current(self):
        first_env, first_digest = self.identity("a" * 40)
        first = load_context(first_env)
        run("activate", first, load_settings(first, first_env))
        second_env, second_digest = self.identity("b" * 40)
        second = load_context(second_env)
        prior_archive = self.root / "releases" / first_digest / "artifact.tar.gz"
        original = Path.read_bytes

        def fail_prior(path):
            if path == prior_archive:
                raise OSError("prior read failed")
            return original(path)

        with patch.object(Path, "read_bytes", fail_prior):
            with self.assertRaisesRegex(OSError, "prior read failed"):
                run("prepare-activate", second, load_settings(second, second_env))
        self.assertEqual((self.root / "current").readlink().parts[1], first_digest)
        self.assertFalse((self.root / ".pending.json").exists())
        self.assertFalse((self.root / ".verified" / (second_digest + ".json")).exists())


if __name__ == "__main__":
    unittest.main()

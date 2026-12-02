"""Managed install command selects one matching Node/npm pair."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class PinnedNpmTests(unittest.TestCase):
    def test_junit_discovery_imports_project_packages_from_script_entry(self):
        script = """
import runpy
import sys
import unittest
from pathlib import Path

root = Path.cwd().resolve()
sys.path = [str(root / "scripts"), *(
    entry for entry in sys.path if entry and Path(entry).resolve() != root
)]
unittest.defaultTestLoader.testNamePatterns = [
    "*test_normalization_and_admission_preserve_source_and_bytes"
]
runpy.run_path("scripts/test-pinned.py")["python_suite"]()
"""
        with tempfile.TemporaryDirectory() as temporary:
            result = subprocess.run(
                [sys.executable, "-c", script],
                env={**os.environ, "FORGE_TEST_REPORT_DIR": temporary},
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((Path(temporary) / "python.xml").is_file())

    def test_browser_tests_use_prepared_environment(self):
        scripts = json.loads(Path("package.json").read_text())["scripts"]
        self.assertEqual(scripts["test:browser"], "playwright test")
        self.assertEqual(scripts["test:browser:setup"], "playwright install --with-deps chromium")

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def pair(self, name, node_version, npm_version):
        directory = self.root / name
        directory.mkdir()
        node = directory / "node"
        node.write_text(f'''#!/bin/sh
case "$1" in
  --version) printf '%s\\n' 'v{node_version}' ;;
  -p) case "$2" in *.engines.node*) printf '%s\\n' '24.18.0' ;; *) printf '%s\\n' '11.19.0' ;; esac ;;
esac
''')
        node.chmod(0o700)
        npm = directory / "npm"
        npm.write_text(f'''#!/bin/sh
if [ "$1" = '--version' ]; then printf '%s\\n' '{npm_version}'; else printf '%s\\n' "$*"; fi
''')
        npm.chmod(0o700)
        return directory

    def run_wrapper(self, path):
        return subprocess.run(["/bin/sh", "scripts/pinned-npm.sh", "run", "build"],
                              env={**os.environ, "PATH": path}, capture_output=True, text=True)

    # Covers REQ-021: mismatching first pair is skipped.
    def test_selects_later_matching_pair(self):
        bad = self.pair("bad", "26.0.0", "11.12.1")
        good = self.pair("good", "24.18.0", "11.19.0")
        result = self.run_wrapper(f"{bad}:{good}")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.strip(), "run build")

    # Covers REQ-021: missing pins fail closed.
    def test_rejects_missing_matching_pair(self):
        bad = self.pair("bad", "26.0.0", "11.12.1")
        result = self.run_wrapper(str(bad))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("unavailable", result.stderr)

    # Covers REQ-021: already pinned pair executes original arguments.
    def test_keeps_original_arguments(self):
        good = self.pair("good", "24.18.0", "11.19.0")
        result = self.run_wrapper(str(good))
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.strip(), "run build")

    def test_test_entry_selects_pinned_toolchain(self):
        scripts = json.loads(Path("package.json").read_text())["scripts"]
        bad = self.pair("bad", "26.0.0", "11.12.1")
        good = self.pair("good", "24.18.0", "11.19.0")
        result = subprocess.run(["/bin/sh", "-c", scripts["test"]],
                                env={**os.environ, "PATH": f"{bad}:{good}:/bin"},
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "run test:pinned")


if __name__ == "__main__":
    unittest.main()

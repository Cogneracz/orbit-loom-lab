"""Run the existing validation suites and emit JUnit reports when Forge requests them."""

import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET


REPORT_DIR = Path(os.environ["FORGE_TEST_REPORT_DIR"]) if os.environ.get("FORGE_TEST_REPORT_DIR") else None


def write_report(name, cases):
    suite = ET.Element("testsuite", name=name, tests=str(len(cases)))
    suite.set("failures", str(sum(case[2] == "failure" for case in cases)))
    suite.set("errors", str(sum(case[2] == "error" for case in cases)))
    suite.set("skipped", str(sum(case[2] == "skipped" for case in cases)))
    for classname, test_name, outcome, detail in cases:
        case = ET.SubElement(suite, "testcase", classname=classname, name=test_name)
        if outcome != "passed":
            ET.SubElement(case, outcome).text = detail
    ET.ElementTree(suite).write(REPORT_DIR / f"{name}.xml", encoding="utf-8", xml_declaration=True)


def run(command):
    result = subprocess.run(command, check=False)
    if result.returncode:
        sys.exit(result.returncode)


def node_suite(name, path, typescript=False):
    command = ["node"]
    if typescript:
        command.append("--experimental-strip-types")
    command.append("--test")
    if REPORT_DIR:
        command.extend([
            "--test-reporter=spec", "--test-reporter-destination=stdout",
            "--test-reporter=junit",
            f"--test-reporter-destination={REPORT_DIR / (name + '.xml')}",
        ])
    run([*command, path])


def go_suite():
    if not REPORT_DIR:
        run(["go", "test", "./wasm"])
        return

    process = subprocess.Popen(["go", "test", "-json", "./wasm"], stdout=subprocess.PIPE, text=True)
    cases = []
    output = {}
    for line in process.stdout:
        event = json.loads(line)
        if event.get("Action") == "output":
            message = event.get("Output", "")
            print(message, end="", flush=True)
            if event.get("Test"):
                output.setdefault(event["Test"], []).append(message)
        if event.get("Test") and event.get("Action") in {"pass", "fail", "skip"}:
            cases.append((event["Package"], event["Test"],
                          {"pass": "passed", "fail": "failure", "skip": "skipped"}[event["Action"]],
                          "".join(output.pop(event["Test"], [])) if event["Action"] != "pass" else ""))
    status = process.wait()
    if status and not any(case[2] == "failure" for case in cases):
        cases.append(("go", "go test ./wasm", "error", f"go test exited with status {status}"))
    write_report("go", cases)
    if status:
        sys.exit(status)


class XmlResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.cases = []

    def addSuccess(self, test):
        super().addSuccess(test)
        self.cases.append((test.__class__.__module__, test._testMethodName, "passed", ""))

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.cases.append((test.__class__.__module__, test._testMethodName,
                           "failure", self._exc_info_to_string(err, test)))

    def addError(self, test, err):
        super().addError(test, err)
        self.cases.append((test.__class__.__module__, str(test),
                           "error", self._exc_info_to_string(err, test)))

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self.cases.append((test.__class__.__module__, test._testMethodName, "skipped", reason))

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err is not None:
            outcome = "failure" if issubclass(err[0], test.failureException) else "error"
            self.cases.append((test.__class__.__module__, str(subtest),
                               outcome, self._exc_info_to_string(err, test)))


def python_suite():
    if not REPORT_DIR:
        run(["python3.14", "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"])
        return
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    tests = unittest.defaultTestLoader.discover("tests", pattern="test_*.py")
    result = unittest.TextTestRunner(resultclass=XmlResult).run(tests)
    write_report("python", result.cases)
    if not result.wasSuccessful():
        sys.exit(1)


if __name__ == "__main__":
    if REPORT_DIR:
        REPORT_DIR.mkdir(parents=True, exist_ok=True)
    node_suite("state", "tests/state.test.ts", typescript=True)
    node_suite("build", "tests/build.test.mjs")
    node_suite("serve", "tests/serve.test.mjs")
    go_suite()
    run(["npm", "run", "build:preview"])
    node_suite("wasm", "tests/wasm.test.ts", typescript=True)
    run(["npm", "run", "test:browser"])
    python_suite()

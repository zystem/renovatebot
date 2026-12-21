import contextlib
import io
import json
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import check_report


def repo(status="onboarded", problems=None, branches=1):
    return {"status": status, "problems": problems or [], "branches": [{}] * branches}


class CheckReport(unittest.TestCase):
    def test_two_repositories_pass(self):
        cases, failed = check_report.verdict({"problems": [], "repositories": {"a/x": repo(), "a/y": repo("activated")}})
        self.assertFalse(failed)
        self.assertEqual([c[0] for c in cases], ["run", "a/x", "a/y"])

    def test_no_repository_fails(self):
        cases, failed = check_report.verdict({"problems": [], "repositories": {}})
        self.assertTrue(failed)
        self.assertEqual(cases[0], ("run", "no repository was processed", []))

    def test_error_of_a_repository_fails(self):
        r = repo(problems=[{"level": 50, "msg": "Repository has unknown error"}])
        cases, failed = check_report.verdict({"problems": [], "repositories": {"a/x": r}})
        self.assertTrue(failed)
        self.assertIn("unknown error", cases[1][1])

    def test_error_of_the_run_fails(self):
        _, failed = check_report.verdict({"problems": [{"level": 60, "msg": "fatal"}], "repositories": {"a/x": repo()}})
        self.assertTrue(failed)

    def test_warning_does_not_fail(self):
        r = repo(problems=[{"level": 40, "msg": "Package lookup failures"}])
        cases, failed = check_report.verdict({"problems": [], "repositories": {"a/x": r}})
        self.assertFalse(failed)
        self.assertIn("1 warning(s)", cases[1][2])

    def test_unknown_status_fails(self):
        _, failed = check_report.verdict({"problems": [], "repositories": {"a/x": repo("unknown")}})
        self.assertTrue(failed)

    def test_bad_report_fails(self):
        for bad in ([], {"problems": []}, {"repositories": []}):
            self.assertTrue(check_report.verdict(bad)[1])

    def test_main_writes_junit_and_fails_on_missing_report(self):
        with tempfile.TemporaryDirectory() as d:
            junit = Path(d) / "j.xml"
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(check_report.main([str(Path(d) / "missing.json"), "--junit", str(junit)]), 1)
            root = ET.parse(junit).getroot()
            self.assertEqual(root.get("failures"), "1")
            good = Path(d) / "r.json"
            good.write_text(json.dumps({"problems": [], "repositories": {"a/x": repo()}}))
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(check_report.main([str(good), "--junit", str(junit)]), 0)
            root = ET.parse(junit).getroot()
            self.assertEqual([c.get("name") for c in root.iter("testcase")], ["run", "a/x"])
            self.assertEqual(root.get("failures"), "0")

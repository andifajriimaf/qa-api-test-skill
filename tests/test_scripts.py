import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_collection
import summarize


@contextlib.contextmanager
def tempfile_dir():
    with tempfile.TemporaryDirectory() as d:
        yield d


def spec():
    return {
        "name": "My API Tests",
        "baseUrl": "https://api.example.com",
        "headers": {"Content-Type": "application/json"},
        "cases": [
            {
                "id": "TC01", "name": "Valid create",
                "method": "POST", "path": "/users",
                "body": {"name": "Andi"},
                "expectedText": "200 OK",
                "expect": {"status": [200], "maxResponseTimeMs": 2000},
            },
            {
                "id": "TC02", "name": "Duplicate request",
                "method": "POST", "path": "/users",
                "headers": {"Authorization": "Bearer {{token}}"},
                "expectedText": "409 or same id",
                "expect": {"sameAsVar": {"field": "id", "var": "bookingid"}},
                "save": {"bookingid": "id"},
            },
        ],
    }


class TestBuildCollection(unittest.TestCase):
    def setUp(self):
        self.col = build_collection.build(spec())

    def test_info_and_schema(self):
        self.assertEqual(self.col["info"]["name"], "My API Tests")
        self.assertIn("v2.1.0", self.col["info"]["schema"])

    def test_base_url_variable(self):
        self.assertEqual(
            self.col["variable"],
            [{"key": "baseUrl", "value": "https://api.example.com"}],
        )

    def test_one_item_per_case_with_name(self):
        self.assertEqual(len(self.col["item"]), 2)
        self.assertEqual(self.col["item"][0]["name"], "TC01 - Valid create")
        self.assertEqual(self.col["item"][1]["name"], "TC02 - Duplicate request")

    def test_method_and_path(self):
        req = self.col["item"][0]["request"]
        self.assertEqual(req["method"], "POST")
        self.assertEqual(req["url"]["raw"], "{{baseUrl}}/users")
        self.assertEqual(req["url"]["path"], ["{{baseUrl}}", "users"])

    def test_headers_merged_with_defaults(self):
        req = self.col["item"][1]["request"]
        keys = {h["key"] for h in req["header"]}
        self.assertIn("Content-Type", keys)      # dari headers default
        self.assertIn("Authorization", keys)     # dari case

    def test_body_as_raw_json(self):
        req = self.col["item"][0]["request"]
        self.assertEqual(req["body"]["mode"], "raw")
        self.assertEqual(json.loads(req["body"]["raw"]), {"name": "Andi"})

    def test_status_and_time_assertions(self):
        script = self.col["item"][0]["event"][0]["script"]["exec"]
        joined = "\n".join(script)
        self.assertIn("oneOf([200])", joined)
        self.assertIn("responseTime).to.be.below(2000)", joined)

    def test_same_as_var_duplicate_check(self):
        script = "\n".join(self.col["item"][1]["event"][0]["script"]["exec"])
        self.assertIn("no duplicate", script)
        self.assertIn("=== 409", script)

    def test_save_stores_collection_variable(self):
        script = "\n".join(self.col["item"][1]["event"][0]["script"]["exec"])
        self.assertIn("collectionVariables.set('bookingid'", script)

    def test_example_restful_booker_spec_builds(self):
        example = json.loads((ROOT / "examples" / "restful-booker" / "cases.json")
                             .read_text(encoding="utf-8"))
        col = build_collection.build(example)
        self.assertEqual(len(col["item"]), len(example["cases"]))
        for case, item in zip(example["cases"], col["item"]):
            self.assertTrue(item["name"].startswith(case["id"]))

    def test_main_writes_collection_file(self):
        with tempfile_dir() as d:
            spec_path = Path(d) / "cases.json"
            out_path = Path(d) / "collection.json"
            spec_path.write_text(json.dumps(spec()), encoding="utf-8")
            code = main_code(["cases.json", "-o", "collection.json"], cwd=d)
            self.assertEqual(code, 0)
            written = json.loads(out_path.read_text(encoding="utf-8"))
            self.assertEqual(len(written["item"]), 2)


def main_code(argv, cwd):
    """Run build_collection's __main__ block with a patched working dir."""
    import os
    import runpy
    old = os.getcwd()
    os.chdir(cwd)
    try:
        sys.argv = ["build_collection.py"] + argv
        runpy.run_path(str(ROOT / "scripts" / "build_collection.py"), run_name="__main__")
        return 0
    finally:
        os.chdir(old)


class TestSummarize(unittest.TestCase):
    def run_summarize(self, report, cases):
        with tempfile_dir() as d:
            report_path = Path(d) / "report.json"
            cases_path = Path(d) / "cases.json"
            report_path.write_text(json.dumps(report), encoding="utf-8")
            cases_path.write_text(json.dumps(cases), encoding="utf-8")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                sys.argv = ["summarize.py", str(report_path), str(cases_path)]
                summarize.main()
            return buf.getvalue()

    def test_pass_fail_table_and_counts(self):
        report = {"run": {"executions": [
            {"item": {"name": "TC01 - Valid"}, "response": {"code": 200}, "assertions": []},
            {"item": {"name": "TC02 - Missing field"}, "response": {"code": 500},
             "assertions": [{"error": {"message": "expected 400, got 500"}}]},
        ]}}
        cases = {"cases": [
            {"id": "TC01", "name": "Valid", "expectedText": "200 OK"},
            {"id": "TC02", "name": "Missing field", "expectedText": "400 Bad Request"},
        ]}
        out = self.run_summarize(report, cases)
        self.assertIn("| TC01 - Valid | 200 OK | 200 | PASS |", out)
        self.assertIn("| TC02 - Missing field | 400 Bad Request | 500 (expected 400, got 500) | FAIL |", out)
        self.assertIn("**1 passed, 1 failed** out of 2", out)

    def test_setup_case_excluded(self):
        report = {"run": {"executions": [
            {"item": {"name": "TC00 - setup"}, "response": {"code": 200}, "assertions": []},
            {"item": {"name": "TC01 - Real"}, "response": {"code": 200}, "assertions": []},
        ]}}
        cases = {"cases": [
            {"id": "TC00", "name": "setup", "setup": True},
            {"id": "TC01", "name": "Real", "expectedText": "200"},
        ]}
        out = self.run_summarize(report, cases)
        self.assertNotIn("TC00", out)
        self.assertIn("1 passed, 0 failed** out of 1", out)

    def test_missing_expected_falls_back_to_expect_keys(self):
        report = {"run": {"executions": [
            {"item": {"name": "TC01 - X"}, "response": {"code": 200}, "assertions": []},
        ]}}
        cases = {"cases": [{"id": "TC01", "name": "X", "expect": {"status": [200]}}]}
        out = self.run_summarize(report, cases)
        self.assertIn("status=[200]", out)


if __name__ == "__main__":
    unittest.main()

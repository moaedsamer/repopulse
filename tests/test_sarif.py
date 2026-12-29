import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from repopulse import formatter
from repopulse.analyzer import SecretFinding
from repopulse.cli import main


class SarifTests(unittest.TestCase):
    def test_empty_audit(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(main(["audit", tmp, "--format", "sarif"]), 0)
        report = json.loads(out.getvalue())
        self.assertEqual(report["version"], "2.1.0")
        (run,) = report["runs"]
        self.assertEqual(run["tool"]["driver"]["name"], "repopulse")
        self.assertEqual(run["results"], [])

    def test_secret_location_and_untrusted_preview(self):
        finding = SecretFinding("目录/a #%.py", 7, "API key", "unsafe-preview")
        report = formatter.format_sarif([finding], [])
        self.assertNotIn(finding.preview, report)
        (result,) = json.loads(report)["runs"][0]["results"]
        self.assertIn(finding.rule, result["message"]["text"])
        location = result["locations"][0]["physicalLocation"]
        self.assertEqual(location["artifactLocation"]["uri"], "%E7%9B%AE%E5%BD%95/a%20%23%25.py")
        self.assertEqual(location["region"]["startLine"], 7)

    def test_strict_audit_writes_both_findings(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app.py").write_text('api_key = "supersecretvalue123"\n', encoding="utf-8")
            (root / "big file.txt").write_bytes(b"x" * (500 * 1024 + 1))
            output = root / "report.sarif"
            status = main(["audit", tmp, "-f", "sarif", "--strict", "--output", str(output)])
            self.assertEqual(status, 1)
            report = output.read_text(encoding="utf-8")
        self.assertNotIn("supersecretvalue123", report)
        run = json.loads(report)["runs"][0]
        self.assertEqual(len(run["results"]), 2)
        results = {item["ruleId"]: item for item in run["results"]}
        self.assertEqual(set(results), {"potential-secret", "large-file"})
        self.assertEqual({rule["id"] for rule in run["tool"]["driver"]["rules"]}, set(results))
        location = results["large-file"]["locations"][0]["physicalLocation"]
        self.assertEqual(location["artifactLocation"]["uri"], "big%20file.txt")
        self.assertNotIn("region", location)

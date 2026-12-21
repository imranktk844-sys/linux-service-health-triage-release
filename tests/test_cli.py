import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "triage.py"
FIXTURES = ROOT / "fixtures"

class TestCLI(unittest.TestCase):
    def run_case(self, status, journal=None, unit="demo-api.service"):
        args = [sys.executable, str(SCRIPT), "--unit", unit, "--status", str(FIXTURES / status)]
        if journal:
            args += ["--journal", str(FIXTURES / journal)]
        return subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=5)

    def test_healthy(self):
        result = self.run_case("healthy.status")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["state"], "healthy")

    def test_failed_and_filters_unrelated_journal(self):
        result = self.run_case("failed.status", "failed.journal")
        self.assertEqual(result.returncode, 1, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["state"], "unhealthy")
        self.assertTrue(any("Failed with result" in item for item in data["evidence"]))
        self.assertFalse(any("unrelated unit" in item for item in data["evidence"]))

    def test_incomplete(self):
        result = self.run_case("incomplete.status")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(json.loads(result.stdout)["state"], "unknown")

    def test_mismatched_unit(self):
        result = self.run_case("failed.status", "failed.journal", "worker.service")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(json.loads(result.stdout)["evidence"], [])

    def test_missing_file(self):
        result = self.run_case("missing.status")
        self.assertEqual(result.returncode, 2)
        self.assertIn("Cannot read", result.stderr)

    def test_invalid_unit(self):
        result = self.run_case("healthy.status", unit="demo-api.timer")
        self.assertEqual(result.returncode, 2)
        self.assertIn("expected a service unit", result.stderr)

    def test_input_limit(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "oversized.status"
            path.write_bytes(b"x" * (1024 * 1024 + 1))
            result = self.run_case(path)
        self.assertEqual(result.returncode, 2)
        self.assertIn("1 MiB", result.stderr)

    def test_mixed_status_does_not_borrow_active_line(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "mixed.status"
            text = (FIXTURES / "incomplete.status").read_text(encoding="utf-8")
            path.write_text(text + "\u25cf worker.service - Worker\n     Active: active (running)\n", encoding="utf-8")
            result = self.run_case(path)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(json.loads(result.stdout)["state"], "unknown")

    def test_application_message_cannot_masquerade_as_systemd(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "wrapped.journal"
            path.write_text("Dec 19 12:31:14 lab app[32]: systemd[1]: demo-api.service: invented error\n", encoding="utf-8")
            result = self.run_case("failed.status", path)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(len(json.loads(result.stdout)["evidence"]), 1)

    def test_activating_service_needs_review(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "starting.status"
            source = (FIXTURES / "healthy.status").read_text(encoding="utf-8")
            path.write_text(source.replace("active (running)", "activating (start)"), encoding="utf-8")
            result = self.run_case(path)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(json.loads(result.stdout)["state"], "needs_review")

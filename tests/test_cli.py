import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from cctv_audit.cli import main

CAMERA = {"name": "Front", "url": "http://camera.local/",
          "authentication_enabled": False, "firmware_current": None, "remote_access_enabled": True}


class CliTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "cameras.json"
        self.path.write_text(json.dumps({"cameras": [CAMERA]}), encoding="utf-8")

    def run_cli(self, args):
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            result = main(args)
        return result, stdout.getvalue(), stderr.getvalue()

    @patch("cctv_audit.cli.check_camera")
    def test_offline_commands_and_default_help_make_no_requests(self, check):
        for args in ([], ["validate", str(self.path)], ["inventory", str(self.path)],
                     ["audit", str(self.path), "--fail-on", "never"]):
            self.assertEqual(self.run_cli(args)[0], 0)
        check.assert_not_called()

    @patch("cctv_audit.cli.check_camera")
    def test_authorization_is_required(self, check):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
            main(["check", str(self.path)])
        self.assertEqual(error.exception.code, 2)
        check.assert_not_called()

    @patch("cctv_audit.cli.check_camera")
    def test_invalid_later_entry_prevents_all_requests(self, check):
        self.path.write_text(json.dumps({"cameras": [CAMERA, {"name": "Invalid", "url": "bad"}]}), encoding="utf-8")
        self.assertEqual(self.run_cli(["check", str(self.path), "--authorized"])[0], 1)
        check.assert_not_called()

    @patch("cctv_audit.cli.check_camera")
    def test_check_status_and_json(self, check):
        for status, expected in (("responding", 0), ("access-restricted", 0),
                                 ("unreachable", 1), ("redirect-not-followed", 1), ("http-error", 1)):
            check.return_value = {**CAMERA, "status": status}
            code, output, _ = self.run_cli(["check", str(self.path), "--authorized", "--json"])
            self.assertEqual(code, expected)
            self.assertEqual(json.loads(output)["cameras"][0]["status"], status)

    def test_audit_thresholds(self):
        self.assertEqual(self.run_cli(["audit", str(self.path)])[0], 1)
        self.assertEqual(self.run_cli(["audit", str(self.path), "--fail-on", "never"])[0], 0)
        camera = {**CAMERA, "authentication_enabled": True}
        self.path.write_text(json.dumps({"cameras": [camera]}), encoding="utf-8")
        self.assertEqual(self.run_cli(["audit", str(self.path)])[0], 0)
        self.assertEqual(self.run_cli(["audit", str(self.path), "--fail-on", "warning"])[0], 1)

    def test_colors_and_json_exports(self):
        report = Path(self.temp.name) / "report.json"
        code, output, _ = self.run_cli(["inventory", str(self.path), "--json", "--color", "always", "-o", str(report)])
        self.assertEqual(code, 0)
        self.assertNotIn("\033", output)
        self.assertEqual(json.loads(output), json.loads(report.read_text(encoding="utf-8")))
        original = report.read_bytes()
        self.assertEqual(self.run_cli(["inventory", str(self.path), "-o", str(report)])[0], 1)
        self.assertEqual(report.read_bytes(), original)
        _, output, _ = self.run_cli(["--color", "always", "inventory", str(self.path)])
        self.assertIn("\033[", output)
        _, output, _ = self.run_cli(["inventory", str(self.path), "--color", "never"])
        self.assertNotIn("\033", output)

    def test_errors_do_not_emit_tracebacks(self):
        self.path.write_text("invalid json", encoding="utf-8")
        code, output, error = self.run_cli(["validate", str(self.path)])
        self.assertEqual(code, 1)
        self.assertEqual(output, "")
        self.assertIn("Error:", error)
        self.assertNotIn("Traceback", error)


if __name__ == "__main__":
    unittest.main()


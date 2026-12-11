import io
import os
import unittest
from unittest.mock import patch

from cctv_audit.terminal import color_enabled, paint, render


class TerminalTests(unittest.TestCase):
    def test_auto_color_respects_no_color_and_redirection(self):
        stream = io.StringIO()
        with patch.dict(os.environ, {}, clear=True), patch("cctv_audit.terminal.os.name", "posix"):
            self.assertFalse(color_enabled("auto", stream))
            stream.isatty = lambda: True
            self.assertTrue(color_enabled("auto", stream))
            with patch.dict(os.environ, {"NO_COLOR": ""}):
                self.assertFalse(color_enabled("auto", stream))
                self.assertTrue(color_enabled("always", stream))
            with patch.dict(os.environ, {"TERM": "dumb"}):
                self.assertFalse(color_enabled("auto", stream))
            self.assertFalse(color_enabled("never", stream))

    def test_untrusted_text_is_sanitized(self):
        self.assertNotIn("\033", paint("test\033[31m\nmessage", "high", False))
        output = render({"cameras": [{"name": "Front", "url": "http://camera/", "status": "unreachable",
                                     "error": "failed"}]})
        self.assertIn("unreachable", output)
        self.assertIn("failed", output)


if __name__ == "__main__":
    unittest.main()


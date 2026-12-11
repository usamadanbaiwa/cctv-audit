import io
import ssl
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from cctv_audit.client import NoRedirect, check_camera, positive_timeout

CAMERA = {"name": "Front", "url": "https://camera.local/"}


class ClientTests(unittest.TestCase):
    @patch("cctv_audit.client.build_opener")
    def test_head_only_and_no_body_read(self, build):
        response = build.return_value.open.return_value.__enter__.return_value
        response.status = 200
        result = check_camera(CAMERA, timeout=2)
        request = build.return_value.open.call_args.args[0]
        self.assertEqual(request.get_method(), "HEAD")
        self.assertEqual(request.full_url, CAMERA["url"])
        self.assertEqual(build.return_value.open.call_args.kwargs["timeout"], 2)
        self.assertEqual(result["status"], "responding")
        response.read.assert_not_called()

    @patch("cctv_audit.client.build_opener")
    def test_http_statuses_and_closed_error_responses(self, build):
        for code, expected in ((301, "redirect-not-followed"), (401, "access-restricted"),
                               (403, "access-restricted"), (405, "http-error"), (503, "http-error")):
            with self.subTest(code=code):
                body = io.BytesIO(b"do not read")
                build.return_value.open.side_effect = HTTPError("url", code, "status", {}, body)
                self.assertEqual(check_camera(CAMERA)["status"], expected)
                self.assertTrue(body.closed)

    @patch("cctv_audit.client.build_opener")
    def test_connection_and_tls_failures(self, build):
        for error in (URLError("offline"), TimeoutError(), URLError(ssl.SSLCertVerificationError("bad cert"))):
            with self.subTest(error=error):
                build.return_value.open.side_effect = error
                result = check_camera(CAMERA)
                self.assertEqual(result["status"], "unreachable")
                if isinstance(getattr(error, "reason", None), ssl.SSLCertVerificationError):
                    self.assertIn("TLS", result["error"])

    def test_redirect_destination_is_not_requested(self):
        self.assertIsNone(NoRedirect().redirect_request(None, None, 302, "", {}, "https://other.local/"))

    @patch("cctv_audit.client.build_opener")
    def test_invalid_input_fails_before_network(self, build):
        for timeout in ("nan", "inf", 0, -1, "invalid"):
            with self.subTest(timeout=timeout), self.assertRaises(ValueError):
                check_camera(CAMERA, timeout=timeout)
        with self.assertRaises(ValueError):
            check_camera({"name": "Front", "url": "http://user:secret@camera/"})
        build.assert_not_called()
        self.assertEqual(positive_timeout("0.5"), 0.5)


if __name__ == "__main__":
    unittest.main()


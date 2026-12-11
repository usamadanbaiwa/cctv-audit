import json
import tempfile
import unittest
from pathlib import Path

from cctv_audit.inventory import load_inventory, validate_url


class InventoryTests(unittest.TestCase):
    def load(self, data):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "cameras.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            return load_inventory(path)

    def test_valid_inventory_and_unknown_settings(self):
        cameras = self.load({"cameras": [{"name": "Front", "url": "https://CAMERA.local"}]})
        self.assertEqual(cameras[0]["url"], "https://camera.local/")
        self.assertIsNone(cameras[0]["firmware_current"])

    def test_ipv6_and_explicit_port(self):
        self.assertEqual(validate_url("https://[2001:db8::1]:8443/admin"), "https://[2001:db8::1]:8443/admin")

    def test_international_hostnames_and_paths_are_encoded(self):
        self.assertEqual(validate_url("https://bücher.example/caméra"),
                         "https://xn--bcher-kva.example/cam%C3%A9ra")

    def test_unsafe_urls_are_rejected(self):
        for url in ("http://user:password@camera.local", "http://camera.local/?token=secret",
                    "http://camera.local/#fragment", "rtsp://camera.local/stream", "http://0.0.0.0",
                    "http://224.0.0.1", "http://camera.local:0", "http://camera.local:99999",
                    "http://camera.local/\n", "http://bad host/", "http://[::1", "http://camera.local/?",
                    "http://camera.local/#", "http://camera.local:abc"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                validate_url(url)

    def test_invalid_inventory_shapes(self):
        for data in ([], {}, {"cameras": []}, {"cameras": {}}, {"cameras": [None]},
                     {"cameras": [{"name": "Front", "url": "http://camera", "extra": True}]},
                     {"cameras": [{"name": "Front", "url": "http://camera", "firmware_current": 1}]},
                     {"cameras": [{"name": "", "url": "http://camera"}]}):
            with self.subTest(data=data), self.assertRaises(ValueError):
                self.load(data)

    def test_duplicates_are_rejected(self):
        for cameras in (
            [{"name": "Front", "url": "http://camera"}, {"name": "front", "url": "http://other"}],
            [{"name": "Front", "url": "http://camera"}, {"name": "Back", "url": "http://camera/"}],
        ):
            with self.subTest(cameras=cameras), self.assertRaises(ValueError):
                self.load({"cameras": cameras})

    def test_size_and_count_limits(self):
        with self.assertRaises(ValueError):
            self.load({"cameras": [{"name": str(i), "url": f"http://camera{i}"} for i in range(101)]})
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "large.json"
            path.write_bytes(b" " * 1_048_577)
            with self.assertRaisesRegex(ValueError, "1 MiB"):
                load_inventory(path)

    def test_bad_json_and_encoding(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            for body in (b"not json", b"\xff"):
                path.write_bytes(body)
                with self.assertRaisesRegex(ValueError, "UTF-8 JSON"):
                    load_inventory(path)


if __name__ == "__main__":
    unittest.main()


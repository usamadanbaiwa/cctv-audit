import unittest

from cctv_audit.audit import audit_inventory


class AuditTests(unittest.TestCase):
    def test_declared_secure_settings_have_no_findings(self):
        result = audit_inventory([{"name": "Front", "url": "https://camera/",
                                  "authentication_enabled": True, "firmware_current": True,
                                  "remote_access_enabled": False}])
        self.assertEqual(result["summary"], {"high": 0, "warning": 0, "unknown": 0})
        self.assertIn("not independently verified", result["basis"])

    def test_risky_settings_and_unknowns_are_distinct(self):
        result = audit_inventory([{"name": "Front", "url": "http://camera/",
                                  "authentication_enabled": False, "remote_access_enabled": True}])
        
        self.assertEqual(result["summary"], {"high": 1, "warning": 2, "unknown": 1})
        
        codes = {item["code"] for item in result["cameras"][0]["findings"]}
        self.assertIn("firmware_current-unknown", codes)

    def test_missing_flags_are_unknown_not_secure(self):
        result = audit_inventory([{"name": "Front", "url": "https://camera/"}])
        self.assertEqual(result["summary"], {"high": 0, "warning": 0, "unknown": 3})


if __name__ == "__main__":
    unittest.main()


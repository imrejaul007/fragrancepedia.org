import unittest
from profile_claims import valid_text,https_source
class ClaimValidation(unittest.TestCase):
    def test_limits(self):
        self.assertEqual(valid_text(" Example ",1,10),"Example")
        with self.assertRaises(ValueError):valid_text("",1,10)
    def test_source(self):
        self.assertEqual(https_source("https://example.org/info"),"https://example.org/info")
        for x in ("http://example.org","https://name:password@example.org","javascript:alert(1)"):
            with self.assertRaises(ValueError):https_source(x)

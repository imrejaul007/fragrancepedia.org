import unittest
from record_ops import parse_import,clean_record
from platform_ext import calculate
class PlatformTests(unittest.TestCase):
    def test_calculation(self):
        self.assertEqual(calculate("finished",1000,10)["fragrance_g"],100)
        self.assertEqual(calculate("wax",1000,10)["total_g"],1100)
        with self.assertRaises(ValueError):calculate("wax",1000,101)
    def test_import(self):
        rows=parse_import(b' slug,kind,title,summary,source_url,source_title\nx,brands,X,Description,https://example.org,Source\n'.replace(b' slug',b'slug'),"csv")
        self.assertEqual(rows[0]["slug"],"x")
        with self.assertRaises(ValueError):clean_record({"slug":"../bad"})
    def test_public_fields(self):
        r=clean_record({"slug":"x","kind":"brands","title":"X","summary":"X","source_url":"https://example.org","source_title":"Source","public_data":{"email":"private@example.org","applications":"candles"}})
        self.assertEqual(r["public_data"],{"applications":"candles"})

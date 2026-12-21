"""Pure intake tests. No database, network or publication is involved."""
import json
import unittest
from unittest.mock import patch
from record_ops import clean_record, parse_import, save_rows

def fixture(**changes):
    return {"slug":"fixture-a","kind":"research","title":"Example research",
            "summary":"Example only","body":"Fixture body",
            "source_url":"https://example.org/source","source_title":"Example source",
            "public_data": {"methodology":"desk research"}, **changes}

class RecordIntakeIntegrityTests(unittest.TestCase):
    def test_malformed_sources_rejected(self):
        for url in ("https://bad host", "https://example.org:99999",
                    "https://example.org\n/path", "https://example",
                    "https://user:pass@example.org", "http://example.org",
                    "https://example.org\\fake"):
            with self.subTest(url=url):
                with self.assertRaises(ValueError): clean_record(fixture(source_url=url))
        self.assertEqual(clean_record(fixture())["source_url"],"https://example.org/source")

    def test_wrong_public_data_type_rejected(self):
        for data in ([], False, 0, [1], "[]"):
            with self.subTest(data=data):
                with self.assertRaises(ValueError): clean_record(fixture(public_data=data))
        self.assertEqual(clean_record(fixture(public_data=None))["public_data"],{})

    def test_duplicate_batch_rejected_before_database_connection(self):
        rows=[fixture(),fixture(title="Different title")]
        with self.assertRaisesRegex(ValueError,"Duplicate record slug"):
            parse_import(json.dumps(rows).encode(),"json")
        with patch("record_ops.db") as db:
            with self.assertRaisesRegex(ValueError,"Duplicate record slug"):
                save_rows(rows,"test")
            db.assert_not_called()
        self.assertEqual(len(parse_import(json.dumps([fixture(),fixture(slug="fixture-b")]).encode(),"json")),2)

import json,unittest
from pathlib import Path
from record_ops import clean_record
class StarterDataTests(unittest.TestCase):
    def test_starter(self):
        rows=json.loads(Path("data/industry-source-drafts.json").read_text())
        self.assertEqual(len(rows),12)
        self.assertEqual(len({r["slug"] for r in rows}),12)
        for r in rows:
            self.assertNotIn("status",r)
            self.assertTrue(clean_record(r)["source_url"].startswith("https://"))

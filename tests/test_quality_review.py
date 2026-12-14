import unittest
from quality_review import inspect,domain,normalized
from reference_data import GUIDE_DATA
class QualityReviewTests(unittest.TestCase):
    def test_duplicates(self):
        rows=[dict(slug=s,kind="suppliers",title="Example",summary="short",body="",source_url="https://example.org",public_data={"website":"https://www.example.org"}) for s in ("a","b")]
        r=inspect(rows)
        self.assertEqual(r["flagged_records"],2)
        self.assertTrue(any(x["reason"]=="shared_website_domain" for x in r["possible_duplicates"]))
        self.assertEqual(domain("https://user:pass@example.org"),"")
    def test_reference_integrity(self):
        self.assertGreaterEqual(len(GUIDE_DATA),24)
        for slug,g in GUIDE_DATA.items():
            self.assertTrue(g["answer"],slug)
            self.assertGreaterEqual(len(g["sections"]),3,slug)
            self.assertTrue(all(u.startswith("https://") for t,u in g["sources"]),slug)
            self.assertTrue(all(k in GUIDE_DATA for k in g["related"]),slug)

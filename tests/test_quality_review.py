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
    def test_invalid_record_does_not_abort_review(self):
        r=inspect([dict(slug="broken",kind="research",title="Test",summary=None,body=None,source_url="https://bad host",public_data=["not","a","mapping"])])
        self.assertEqual(r["flagged_records"],1)
        self.assertIn("invalid_public_data",r["findings"][0]["flags"])
        self.assertIn("invalid_source_url",r["findings"][0]["flags"])
        for url in ("https://example.org:99999","https://bad host","https://example", "https://user:pass@example.org"):
            self.assertEqual(domain(url),"")
        self.assertEqual(domain("https://www.example.org/path"),"example.org")
    def test_reference_integrity(self):
        self.assertGreaterEqual(len(GUIDE_DATA),24)
        for slug,g in GUIDE_DATA.items():
            self.assertTrue(g["answer"],slug)
            self.assertGreaterEqual(len(g["sections"]),3,slug)
            self.assertTrue(all(u.startswith("https://") for t,u in g["sources"]),slug)
            self.assertTrue(all(k in GUIDE_DATA for k in g["related"]),slug)

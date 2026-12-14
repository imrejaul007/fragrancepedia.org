import unittest
import json
from country_sourcing import COUNTRIES, DATA, sitemap_paths, get
class Handler:
    def reply(self,status,body,content_type=None):
        self.status,self.body,self.content_type=status,body,content_type
class CountrySourcingTests(unittest.TestCase):
    def test_pages(self):
        self.assertEqual(len(COUNTRIES),18)
        for path in sitemap_paths():
            h=Handler()
            self.assertTrue(get(h,path,{}))
            self.assertEqual(h.status,200)
            self.assertIn('rel="canonical"',h.body)
            self.assertIn(path,h.body)
    def test_api(self):
        h=Handler()
        get(h,"/api/v1/sourcing",{"country":["id"]})
        r=json.loads(h.body)
        self.assertEqual(r["countries"][0]["country"],"Indonesia")
        self.assertIn("not observed user searches",r["method"])
        self.assertEqual(len(r["countries"][0]["queries"]),5)
    def test_filter(self):
        h=Handler();get(h,"/sourcing",{"q":["Pakistan"]})
        self.assertIn("/sourcing/pk",h.body)
        self.assertNotIn("/sourcing/us",h.body)
        self.assertIn("noindex,follow",h.body)
    def test_invalid(self):
        for path,a in [("/sourcing/no-such-country",{}),("/api/v1/sourcing",{"country":["zz"]})]:
            h=Handler();get(h,path,a);self.assertEqual(h.status,404)
    def test_dataset(self):
        for code,r in COUNTRIES.items():
            self.assertEqual(len(code),2)
            self.assertTrue(r["source"].startswith("https://"))
            self.assertEqual(len(set(r["queries"])),5)

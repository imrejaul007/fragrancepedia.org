import unittest
import json
from country_sourcing import COUNTRIES, DATA, sitemap_paths, get
class Handler:
    def reply(self,status,body,content_type=None):
        self.status,self.body,self.content_type=status,body,content_type
class CountrySourcingTests(unittest.TestCase):
    def test_pages(self):
        self.assertEqual(len(COUNTRIES),39)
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
    def test_priority_and_dates(self):
        from market_coverage import PRIORITY
        from country_sourcing import matching_country
        self.assertFalse(set(PRIORITY)-{k.upper() for k in COUNTRIES})
        self.assertEqual(matching_country("Czech Republic"),"cz")
        for code in ("us","cn","kr","eg","th"):
            h=Handler()
            get(h,"/api/v1/sourcing",{"country":[code]})
            row=json.loads(h.body)["countries"][0]
            get(h,"/sourcing/"+code,{})
            self.assertIn(row["as_of"],h.body)
            self.assertIn(row["source"],h.body)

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

    def test_local_search_and_examples(self):
        from country_sourcing import matching_country
        for query, code in [("esencias aromáticas España","es"), ("Brasil","br"),
                            ("キャンドル用フレグランスオイル","jp"), ("Fragrance oils Dubai", "ae"),
                            ("bulk UK oils", "gb"), ("Indianapolis", None)]:
            self.assertEqual(matching_country(query), code)
        for code, record in COUNTRIES.items():
            if "inquiry" in record:
                h = Handler()
                get(h, "/sourcing/" + code, {})
                self.assertIn('lang="' + record["inquiry"]["lang"] + '" dir="auto"', h.body)
                self.assertIn(record["inquiry"]["phrase"], h.body)

    def test_supplier_candidates(self):
        from pathlib import Path
        from record_ops import clean_record
        rows = [clean_record(r) for r in json.loads(Path("data/supplier-candidates.json").read_text())]
        self.assertEqual(len(rows), 13)
        self.assertEqual(len(set(r["slug"] for r in rows)), len(rows))
        for r in rows:
            self.assertEqual(r["kind"], "suppliers")
            self.assertIn(r["country_code"].lower(), COUNTRIES)
            self.assertIn("limitations", r["public_data"])

    def test_business_location_suggestions(self):
        from country_sourcing import directory_suggestion
        def lookup(kind, query, code, page):
            return ["profile"] if (kind,query,code,page)==("suppliers","","CA",1) else []
        def suggest(q, code="ca"):
            return directory_suggestion(q, code, lookup, "".join)
        self.assertIn('/suppliers?country=CA', suggest("fragrance oil suppliers in Canada"))
        for q in ["buyers in Canada","buyers and suppliers in Canada","manufacturers in Canada",
                  "fragrance oil supplier and manufacturer in Canada","Canadian fragrance ingredients"]:
            self.assertEqual(suggest(q),"")
        self.assertEqual(suggest("suppliers", None),"")

class EvidenceBoundaryTests(unittest.TestCase):
    def test_bahrain_source_is_local_retail_only(self):
        r = COUNTRIES["bh"]
        self.assertEqual(r["currency"], "BHD")
        self.assertIn("en-bh.ajmal.com/", r["source"])
        self.assertIn("retail", r["source_title"])
        self.assertNotEqual(r["source"], COUNTRIES["sa"]["source"])

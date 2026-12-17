import unittest
from learning import entries
from reference_data import GUIDE_DATA
from country_sourcing import COUNTRIES, matching_country
from knowledge import answer

class DiscoveryCoverage(unittest.TestCase):
    def test_all_guides(self):
        rows=list(entries())
        self.assertEqual(len(rows),len(GUIDE_DATA))
        self.assertEqual({r["slug"] for r in rows},set(GUIDE_DATA))
        for r in rows:
            refs=answer(r["question"])["references"]
            self.assertEqual(refs[0]["url"],r["url"],r["question"])
            self.assertEqual(len(refs),len({item["url"] for item in refs}))
    def test_markets(self):
        for code,row in COUNTRIES.items():
            for query in row["queries"]:
                self.assertEqual(matching_country(query),code,query)
                self.assertTrue(answer(query)["references"][0]["url"].endswith("/sourcing/"+code),query)
        self.assertIsNone(matching_country("suppliers in Canada and Japan"))
        self.assertEqual(list(entries("xyz-no-match")),[])

import unittest
from knowledge import answer,glossary_search
from glossary_data import TERMS
from reference_data import GUIDE_DATA
class KnowledgeTests(unittest.TestCase):
    def test_entries(self):
        self.assertEqual(len(TERMS),40)
        for r in TERMS.values():self.assertIn(r["related"],GUIDE_DATA)
    def test_lookup(self):
        self.assertEqual(glossary_search("CAS Registry Number")[0]["slug"],"cas-number")
        self.assertTrue(answer("What is an SDS?")["references"])
        self.assertEqual(answer("zxqxy unknownxyz")["status"],"insufficient_reference_coverage")
    def test_citations(self):
        for r in answer("vanillin")["references"]:self.assertTrue(r["sources"])

class RetrievalTests(unittest.TestCase):
    def test_compound_questions(self):
        from materials import DATA
        for row in DATA.values():
            name = row["name"]
            for query in [name, row["cas"], f"What is {name}?", f"What is the CAS number for {name}?"]:
                self.assertEqual(answer(query)["references"][0]["url"],row["url"],query)

    def test_intents(self):
        from reference_library import search
        for query, path in [("What is fragrance oil?","/glossary/fragrance-oil"),
                            ("What is vanillin?","/materials/vanillin"),
                            ("What is the CAS number for geraniol?","/materials/geraniol"),
                            ("What is the difference between fragrance oil and essential oil?","/guides/fragrance-oil-vs-essential-oil"),
                            ("oudh","/guides/oud-and-agarwood"), ("white musk","/guides/white-musk")]:
            self.assertTrue(answer(query)["references"][0]["url"].endswith(path), query)
        self.assertEqual(search("fragrance oil for candles")[0]["slug"],"candle-trial")
        self.assertEqual(search("how to make perfume")[0]["slug"],"fine-fragrance-oil-trials")
        self.assertIn("buy-fragrance-oils-wholesale",[g["slug"] for g in search("wholesale")])

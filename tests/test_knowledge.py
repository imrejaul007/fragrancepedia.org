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

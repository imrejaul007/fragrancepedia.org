import unittest
from reputation import WEIGHTS,score
class ReputationTests(unittest.TestCase):
    def test_complete_evidence(self):
        criteria={k:80 for k in WEIGHTS}
        refs={k:["https://example.org/evidence"] for k in WEIGHTS}
        self.assertEqual(score(criteria,refs),80)
        refs.pop("product_quality")
        with self.assertRaises(ValueError):score(criteria,refs)
    def test_invalid(self):
        with self.assertRaises(ValueError):score({}, {})

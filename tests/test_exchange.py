import unittest
from exchange import number,txt
class ExchangeTests(unittest.TestCase):
    def test_quantities(self):
        self.assertEqual(number({"x":"2.5"},"x"),2.5)
        for v in ("NaN","Infinity","0","-1"):
            with self.assertRaises(ValueError):number({"x":v},"x")
    def test_text(self):
        with self.assertRaises(ValueError):txt({"x":" "},"x")

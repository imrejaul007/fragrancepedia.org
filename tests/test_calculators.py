import unittest
from professional_tools import calc,TOOLS
class CalcTests(unittest.TestCase):
    def test_every_tool(self):
        for k,(_,v) in TOOLS.items():self.assertTrue(calc(k,v),k)
    def test_dilution(self):
        self.assertEqual(calc("stock-dilution",dict(final_g=100,stock_percent=50,target_percent=10))["stock_g"],20)
        with self.assertRaises(ValueError):calc("stock-dilution",dict(final_g=100,stock_percent=10,target_percent=50))
    def test_cost(self):
        self.assertEqual(calc("unit-price",dict(price=25,mass_g=100))["price_per_kg"],250)

import unittest
from unittest.mock import patch
from trade_explorer import filters, results, render, SIZE
from mcp_api import openapi


class TradeExplorerTests(unittest.TestCase):
    def test_filter_contract(self):
        self.assertEqual(filters({"reporter":"are", "year":"2024", "flow":"x", "classification":"h6"}),
                         dict(reporter="ARE", year="2024", flow="X", classification="H6"))
        for key,value in [("reporter","AE"), ("year","2024-25"), ("classification","H7"),
                          ("flow","RX"), ("page","0"), ("batch","1")]:
            with self.assertRaises(ValueError):
                filters({key:value})
        spec = openapi()["paths"]["/api/v1/trade-statistics"]["get"]["parameters"]
        self.assertEqual({s["name"] for s in spec}, {"reporter","year","flow","classification","page"})

    @patch("trade_explorer.db")
    def test_pagination_and_public_fields(self, db):
        execute = db.return_value.__enter__.return_value.execute
        row = dict(reporter_iso="ARE", year=2024, classification="H6", flow="M",
                   value_usd=0, net_weight_kg=None, methodology="<tag>",
                   reviewed_at="2026-12-14", source_url="https://example.org/")
        execute.return_value.fetchall.return_value = [row]*(SIZE+1)
        summary = results(dict(page="2", reporter="are"))
        sql, params = execute.call_args.args
        self.assertIn("FROM public_trade_indicators", sql)
        for key in ["data_import_batches","rights_note","reviewer","payload"]:
            self.assertNotIn(key,sql)
        self.assertEqual(params, ["ARE", SIZE+1, SIZE])
        self.assertEqual(len(summary["data"]), SIZE)
        html = render(summary)
        for key in ["Previous", "Next", "USD 0", "Unavailable", "&lt;tag&gt;", "reporter=ARE&amp;page=3"]:
            self.assertIn(key,html)
        self.assertNotIn("<tag>",html)

    @patch("trade_explorer.db")
    def test_empty_is_not_zero(self, db):
        db.return_value.__enter__.return_value.execute.return_value.fetchall.return_value = []
        result = results({})
        self.assertFalse(result["has_more"])
        self.assertNotIn("USD 0", render(result))
        self.assertIn("No reviewed observations", render(result))

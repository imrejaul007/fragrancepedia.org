import json
import unittest
from unittest.mock import patch
from datetime import date

from market_coverage import PRIORITY, REGIONS, API
from platform_ext import countries
from server import Handler
from mcp_api import openapi


class Request:
    def __init__(self, path):
        self.path = path
        Handler.route(self)

    def reply(self, status, body, *args):
        self.status, self.body = status, body


class MarketCoverage(unittest.TestCase):
    def test_partition(self):
        codes = " ".join(REGIONS.values()).split()
        self.assertCountEqual(codes, dict(countries()).keys())
        self.assertEqual(len(REGIONS), 13)
        self.assertEqual(len(set(PRIORITY)), 30)
        self.assertEqual(PRIORITY[0], "US")
        self.assertTrue(set(PRIORITY) <= set(codes))
        self.assertIn(API, openapi()["paths"])

    @patch("platform_ext.db")
    def test_market_projection(self, db):
        query = db.return_value.__enter__.return_value.execute
        query.return_value.fetchall.return_value = [
            dict(country_code="US", total=3, dated=2, latest=date(2026, 12, 10), private="hidden")]
        result = Request(API+"?country=us")
        self.assertEqual(result.status, 200)
        self.assertIn("status='published'", query.call_args.args[0])
        self.assertNotIn("hidden", result.body)
        market, = json.loads(result.body)["markets"]
        self.assertEqual(market["latest_review"], "2026-12-10")
        self.assertEqual(market["dated_records"], 2)
        self.assertTrue(market["guide_source"].startswith("https://"))
        self.assertEqual(len(json.loads(Request(API).body)["markets"]), len(countries()))
        page = Request("/country-directory").body
        self.assertIn('href="/country-directory/us"', page)
        self.assertNotIn('href="/country-directory/gb"', page)
        self.assertEqual(page.count("<details><summary>"), 13)
        for code, expected in [("zz",404), ("USA",400)]:
            response = Request(API+"?country="+code)
            self.assertEqual(response.status, expected)
            self.assertIn("error", json.loads(response.body))

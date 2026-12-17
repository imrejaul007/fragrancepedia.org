from unittest import TestCase
from trade_reading import comparison, page, REPORTS
from country_sourcing import sitemap_paths


class ReadingTest(TestCase):
    def test_rounding_and_base(self):
        self.assertEqual(comparison("148366.24", "187216.42"), ("148.37", "187.22", "+26.2%"))
        self.assertRaises(ValueError, comparison, "0", "200")

    def test_sources(self):
        result = page()
        self.assertIn("/reading-trade-data", sitemap_paths())
        for iso, _, _ in REPORTS.values():
            for year in (2023, 2024):
                self.assertIn(f'/country/{iso}/year/{year}/tradeflow/Imports/partner/ALL/product/330290',result)
        self.assertIn("UN Comtrade",result)
        self.assertIn("+2.4%",result)
        self.assertIn("+10.73",result)
        self.assertIn("WITS terms",result)
        self.assertNotIn("million US dollars\"",result)

from decimal import Decimal
import unittest
from unittest.mock import patch

from mcp_api import openapi, TOOLS
from trade_compare import API, compare, render, selection

ARGS = dict(reporter="are", year="2025", flow="m", classification="h6")


def example(year, value, code=784):
    return dict(year=year, reporter_code=code, is_reported=True, value_usd=Decimal(value),
                methodology="sample <review>", reviewed_at="2026-12-14",
                source_url="https://example.org/?a=1&b=2")


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        patcher = patch("trade_compare.db")
        self.execute = patcher.start().return_value.__enter__.return_value.execute
        self.addCleanup(patcher.stop)

    def pair(self, *rows):
        self.execute.return_value.fetchall.return_value = list(rows)
        return compare(ARGS)

    def test_contract(self):
        for key, value in [("year","1990"),("reporter","AE"),("flow",""),("page","1"),
                           ("classification","HS"),("reporter","aße")]:
            with self.assertRaises(ValueError):
                selection(dict(ARGS, **{key:value}))
        with self.assertRaises(ValueError):
            selection({})
        params = openapi()["paths"][API]["get"]["parameters"]
        self.assertEqual({p["name"] for p in params if p["required"]}, set(ARGS))
        tool = next(t for t in TOOLS if t["name"] == "compare_trade_years")
        self.assertEqual(set(tool["inputSchema"]["required"]), set(ARGS))
        self.assertIn("Compare annual", render())

    def test_matched(self):
        result = self.pair(example(2024, "3.00"), example(2025, "1.00"))
        query, args = self.execute.call_args.args
        self.assertEqual(args, ("ARE", 2024, 2025, "M", "H6"))
        self.assertIn("FROM public_trade_indicators", query)
        self.assertIn("commodity_code='330290'", query)
        for key in ("data_import_batches","rights_note","payload","reviewer"):
            self.assertNotIn(key, query)
        self.assertEqual(result["change_usd"], "-2.00")
        self.assertEqual(result["change_percent"], "-66.67")
        self.assertEqual(result["status"], "matched")
        self.assertIn("&lt;review&gt;", render(result))
        self.assertIn("a=1&amp;b=2", render(result))

    def test_zero_years(self):
        result = self.pair(example(2024, 0), example(2025, 5))
        self.assertEqual(result["status"], "zero_base")
        self.assertEqual(result["change_usd"], "5")
        self.assertIsNone(result["change_percent"])
        self.assertIn("starting value is zero", render(result))
        result = self.pair(example(2024, 5), example(2025, 0))
        self.assertEqual(result["change_percent"], "-100.00")

    def test_no_inference(self):
        for rows in [[], [example(2025, 12)], [example(2024, 23), example(2025, 12, 785)]]:
            result = self.pair(*rows)
            self.assertEqual(result["status"], "ambiguous_reporter" if len(rows)==2 else "missing_observation")
            self.assertIsNone(result["change_usd"])
            self.assertIsNone(result["change_percent"])
            self.assertNotIn("USD 0", render(result))

    def test_mobile_and_desktop(self):
        """Run with Chrome on the hosted CI runner. No external page requests."""
        import shutil
        import subprocess
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from server import shell, STYLE_LINK, NAV_SCRIPT

        browser = shutil.which("google-chrome")
        if not browser:
            self.skipTest("Google Chrome unavailable")
        from learning import research
        css = Path("style.css").read_text()
        check = """<script>
        const form = document.querySelector('main form');
        const data = new FormData(form);
        const fits = document.documentElement.scrollWidth <= innerWidth;
        const ready = form.checkValidity() && data.get('year') === '2025' &&
          data.get('reporter') === 'ARE' && data.get('flow') === 'M' &&
          data.get('classification') === 'H6' && document.querySelectorAll('article').length === 2;
        const bench = document.getElementById('workbench');
        bench.querySelector('button').click();
        const quote = bench.querySelector('output').textContent;
        const works = quote.includes('A 150') && quote.includes('B 155') &&
          document.documentElement.scrollWidth <= innerWidth;
        document.body.dataset.verified = fits && ready && works ? 'pass' : 'fail';
        </script>"""
        with TemporaryDirectory() as folder:
            target = Path(folder) / "test.html"
            for width, pair in [(375, self.pair()),
                                (1280, self.pair(example(2024, 3), example(2025, 2)))]:
                page = shell("Trade comparison", "Check", "/trade-statistics/compare",
                             render(pair) + research().split('<article class="reference-body">')[1].split('</article>')[0], noindex=True)
                page = page.replace(NAV_SCRIPT, "").replace(STYLE_LINK,
                                    '<style>' + css + '</style>')
                target.write_text(page.replace('</body>', check + '</body>'))
                result = subprocess.run([browser, '--headless', '--disable-gpu',
                    '--disable-background-networking', '--disable-component-update', '--disable-sync', '--no-first-run', '--no-default-browser-check',
                    '--user-data-dir=' + folder + '/profile-' + str(width), '--window-size=' + str(width) + ',900',
                    '--dump-dom', target.as_uri()], capture_output=True, text=True,
                    check=True, timeout=90)
                self.assertIn('data-verified="pass"', result.stdout)

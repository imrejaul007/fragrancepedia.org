import io
import unittest
from urllib.error import URLError
from scripts.monitor_public import check, ORIGIN


class MonitorTest(unittest.TestCase):
    def probe(self, path, body, target=None):
        response = io.BytesIO(body.encode())
        response.status = 200
        response.geturl = lambda: ORIGIN + (target or path)
        return check(path, lambda req, timeout: response)

    def test_records_require_json(self):
        self.assertTrue(self.probe("/api/v1/records", '{"records":[]}')["ok"])
        for content in ("<h1>Fragrancepedia</h1>", "[]", '{"records":null}'):
            self.assertFalse(self.probe("/api/v1/records", content)["ok"])

    def test_redirect_and_timeout(self):
        self.assertFalse(self.probe("/robots.txt", "OAI-SearchBot", "/")["ok"])
        def timeout_error(req, timeout):
            raise URLError(TimeoutError("private details"))
        result = check("/", timeout_error)
        self.assertEqual(result["error"], "TimeoutError")
        self.assertNotIn("private details", str(result))

    def test_sitemap_origin(self):
        for suffix in ("/sitemap-core.xml", "/sitemaps/core.xml"):
            body = f"<sitemapindex><sitemap><loc>{ORIGIN}{suffix}</loc></sitemap></sitemapindex>"
            self.assertTrue(self.probe("/sitemap.xml", body)["ok"])
            self.assertFalse(self.probe("/sitemap.xml", body.replace(ORIGIN,"https://example.org"))["ok"])

    def test_coverage_counts_do_not_include_individuals(self):
        from scripts.monitor_public import counts
        stats = counts("/api/v1/trade-statistics","data",{"data":[],"has_more":False})
        self.assertEqual(stats["first_page"],0)
        payload = {"records":[{"kind":"buyers","title":"private marker"}],"has_more":False}
        result = counts("/api/v1/records","records",payload)
        self.assertEqual(result["first_page_by_kind"]["buyers"],1)
        self.assertNotIn("private marker",str(result))

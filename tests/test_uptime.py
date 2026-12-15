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

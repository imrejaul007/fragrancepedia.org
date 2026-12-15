import json
import re
import unittest
from server import Handler, homepage
from publication import EXAMPLES, REVISED, excerpt
from unittest.mock import patch


class Page:
    def __init__(self,path):
        self.path = path
        Handler.route(self)

    def reply(self,status,body,*args):
        self.html = body
        self.status = status
        self.graph = json.loads(re.search('application/ld\\+json">(.*?)</script>',body)[1])["@graph"]
        self.web = next(item for item in self.graph if item["@type"]=="WebPage")


class PublicationTests(unittest.TestCase):
    def test_provenance(self):
        for slug in EXAMPLES:
            path = "/materials/"+slug
            page = Page(path)
            self.assertIn("Check a supplier label",page.html)
            self.assertIn(REVISED[path],page.html)
            self.assertEqual(REVISED[path],page.web["dateModified"])
            self.assertGreaterEqual(len(page.web["citation"]),3)
            self.assertIn("Independent technical review has not been recorded",page.html)
        self.assertTrue(Page("/glossary/fragrance-oil").web["citation"])
        self.assertNotIn("dateModified",Page("/glossary/fragrance-oil").web)

    def test_preview_and_corrections(self):
        self.assertIn("/art/candle.webp",Page("/guides/candle-trial").html)
        self.assertIn("issues/new?",Page("/corrections").html)
        self.assertNotIn("compare prices",excerpt("A short opening. "+"words "*60+"compare prices"))
        self.assertLessEqual(len(excerpt("word "*100)),160)
        self.assertNotIn("registered nonprofit",homepage().lower())

    @patch.dict("os.environ",{"FP_OPERATOR_NAME":"Example & test","FP_SUBMISSIONS_ENABLED":"0"})
    def test_disclosure(self):
        self.assertIn("Example &amp; test",Page("/transparency").html)
        self.assertNotIn('href="/submit"',Page("/corrections").html)

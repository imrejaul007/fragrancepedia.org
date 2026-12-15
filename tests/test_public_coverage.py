import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET
import re
from server import Handler,SITE
from materials import DATA
from country_sourcing import COUNTRIES


class Get:
    def __init__(self,path):
        self.path=path
        Handler.route(self)

    def reply(self,status,body,*args):
        self.status,self.body=status,body


class CoverageTests(unittest.TestCase):
    def test_navigation_depth(self):
        body=Get("/materials").body
        results = [body]+[Get(p).body for p in set(re.findall(r'href="(/materials[?]page=[0-9]+)"',body))]
        self.assertEqual(len(results),23)
        links = set(re.findall('href="/materials/([^"?]+)"',"".join(results)))
        self.assertFalse(set(DATA)-links)

    @patch("server.db")
    def test_sitemap(self,db):
        cursor=db.return_value.__enter__.return_value.execute.return_value
        cursor.fetchall.return_value=[]
        cursor.fetchone.return_value=None
        index=ET.fromstring(Get("/sitemap.xml").body)
        self.assertEqual(index.find(".//{*}loc").text,SITE+"/sitemap-core.xml")
        xml=Get("/sitemap-core.xml").body
        self.assertEqual(xml,Get("/sitemaps/core.xml").body)
        paths=[x.text.removeprefix(SITE) for x in ET.fromstring(xml).findall(".//{*}loc")]
        self.assertEqual(len(set(paths)),len(paths))
        self.assertNotIn("/studies",paths)
        self.assertNotIn("/languages",paths)
        for code in COUNTRIES:
            self.assertIn("/sourcing/"+code,paths)

    @patch("platform_ext.db")
    def test_market_counts(self,db):
        cursor=db.return_value.__enter__.return_value.execute.return_value
        cursor.fetchall.return_value=[dict(country_code="AE",total=2)]
        body=Get("/country-directory").body
        self.assertIn('href="/country-directory/ae"',body)
        self.assertIn('href="/sourcing/ng"',body)
        self.assertNotIn('href="/country-directory/ng"',body)

    @patch("localization.db")
    def test_language_counts(self,db):
        cursor=db.return_value.__enter__.return_value.execute.return_value
        cursor.fetchall.return_value=[]
        self.assertIn('noindex,follow',Get("/languages").body)
        cursor.fetchall.return_value=[dict(locale="ar",total=2)]
        html=Get("/languages").body
        self.assertIn('href="/lang/ar"',html)
        self.assertNotIn('href="/lang/fr"',html)

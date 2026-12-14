import json
import re
import unittest
from email.message import Message
from unittest.mock import patch
from xml.etree import ElementTree as ET

import materials
import mcp_api
import server


class Request:
    def __init__(self, path):
        self.path = path
        self.headers = Message()
        self.headers["Content-Type"] = "application/json"

    def reply(self, status, body, typ="text/html"):
        self.status, self.body, self.typ = status, body, typ


class MaterialTests(unittest.TestCase):
    def get(self, path, status=200):
        req = Request(path)
        server.Handler.route(req)
        self.assertEqual(req.status, status)
        return req.body

    def test_identifiers(self):
        self.assertEqual(len(materials.DATA), 12)
        self.assertEqual(len({r["cas"] for r in materials.DATA.values()}), 12)
        for row in materials.DATA.values():
            digits = row["cas"].replace("-", "")
            check = sum(i*int(x) for i,x in enumerate(digits[-2::-1], 1))
            self.assertEqual(check % 10, int(digits[-1]))
            self.assertEqual(materials.search("CAS RN " + digits), [row])
            self.assertIn(row, materials.search(row["aliases"][0]))
            self.assertIn(row["compare_with"], materials.DATA)
            self.assertIn(row["cas"], row["source_url"])

    def test_disambiguation(self):
        self.assertEqual({r["slug"] for r in materials.search("C₁₀H₁₈O")}, {"linalool","geraniol","nerol"})
        self.assertEqual(materials.search("vanillin")[0]["slug"], "vanillin")
        self.assertEqual(materials.search("ethyl vanillin")[0]["cas"], "121-32-4")
        self.assertEqual(materials.search("CAS 106-24-2"), [])
        self.assertEqual(materials.search("CAS"), [])
        self.assertEqual(materials.search("???"), [])

    @patch("server.db", side_effect=AssertionError("unexpected database lookup"))
    def test_profiles_and_api(self, _db):
        for slug, row in materials.DATA.items():
            html = self.get("/materials/" + slug)
            self.assertIn('rel="canonical" href="' + row["url"] + '"', html)
            self.assertIn(row["source_url"], html)
            graph = json.loads(re.search(r'application/ld\+json">(.*?)</script>', html)[1])
            entity = next(n for n in graph["@graph"] if n["@type"] == "MolecularEntity")
            self.assertEqual(entity["identifier"]["value"], row["cas"])
            self.assertEqual(entity["molecularFormula"], row["formula"])
            self.assertEqual(json.loads(self.get("/api/v1/materials/"+slug))["material"], row)
        self.get("/materials/extra/vanillin", 404)
        self.get("/api/v1/materials/missing", 404)

    def test_comparison(self):
        self.assertIn("Both compounds", self.get("/materials/compare"))
        self.assertIn("Vanillin vs Ethyl vanillin", self.get("/materials/compare?first=vanillin&second=ethyl-vanillin"))
        self.get("/materials/compare?first=nerol&second=nerol", 400)
        self.get("/materials/compare?first=unknown", 400)
        html = self.get("/materials?q=%3Cscript%3E")
        self.assertNotIn("<script>", html)
        self.assertIn("noindex,follow", html)

    def test_machine_interfaces(self):
        self.assertIn("/api/v1/materials/{slug}", mcp_api.openapi()["paths"])
        h = Request("/api/mcp")
        mcp_api.handle(h, {"jsonrpc":"2.0","id":1,"method":"tools/call",
                           "params":{"name":"search_aroma_compounds","arguments":{"q":"121-33-5"}}})
        result = json.loads(json.loads(h.body)["result"]["content"][0]["text"])["data"]
        self.assertEqual(result, json.loads(self.get("/api/v1/materials?q=121-33-5"))["materials"])
        self.assertEqual(result[0]["name"], "Vanillin")

    @patch("server.db")
    def test_discoverability(self, db):
        db.return_value.__enter__.return_value.execute.return_value.fetchall.return_value = []
        urls = [n.text for n in ET.fromstring(self.get("/sitemaps/core.xml")).findall(".//{*}loc")]
        self.assertIn(server.SITE+"/materials", urls)
        for r in materials.DATA.values():
            self.assertIn(r["url"], urls)
        self.assertNotIn(server.SITE+"/materials/compare", urls)
        self.assertIn("/materials/vanillin", self.get("/search?q=121-33-5"))
        self.assertIn("/materials", self.get("/ingredients"))
        self.assertIn("/materials", self.get("/llms.txt"))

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
        self.assertEqual(len(materials.DATA), 536)
        self.assertEqual(len({r["cas"] for r in materials.DATA.values()}), len(materials.DATA))
        for row in materials.DATA.values():
            digits = row["cas"].replace("-", "")
            check = sum(i*int(x) for i,x in enumerate(digits[-2::-1], 1))
            self.assertEqual(check % 10, int(digits[-1]))
            self.assertEqual(materials.search("CAS RN " + digits), [row])
            self.assertIn(row, materials.search(row["name"]))
            for alias in row["aliases"]:
                self.assertIn(row, materials.search(alias))
            self.assertIn(row["compare_with"], materials.DATA)
            self.assertIn(row["cas"], row["source_url"])

    def test_disambiguation(self):
        self.assertEqual({r["slug"] for r in materials.search("C₁₀H₁₈O")}, {k for k,r in materials.DATA.items() if r["formula"]=="C10H18O"})
        self.assertTrue({"linalool","geraniol","nerol","eucalyptol"} <= {r["slug"] for r in materials.search("C10H18O")})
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
            self.assertEqual(entity["inChIKey"], row["inchikey"])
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

    def test_keys_and_exact_names(self):
        from identity_check import check
        self.assertEqual(len({r["inchikey"] for r in materials.DATA.values()}), len(materials.DATA))
        for row in materials.DATA.values():
            self.assertRegex(row["inchikey"], "^[A-Z]{14}-[A-Z]{10}-[A-Z]$")
            self.assertEqual(materials.search("InChIKey=" + row["inchikey"].lower()), [row])
            for name in [row["name"], *row["aliases"]]:
                result = check(dict(name=name, cas=row["cas"]))
                self.assertEqual(result["status"], "match", name)
                self.assertEqual(result["by_name"], row)
        self.assertEqual({r["name"] for r in materials.search("C8H8O3")}, {"Vanillin","Methyl salicylate","Methyl p-hydroxybenzoate"})
        self.assertEqual(materials.search("12-133-5"), [])

    def test_check_states(self):
        from identity_check import check
        for name, cas, status in [
            ("Cinnamal", "104552", "match"), ("cis-Geraniol","CAS RN 106–25–2","match"),
            ("Geraniol","106-25-2","mismatch"), ("Nerol","106-25-3","invalid_checksum"),
            ("Vanillin","12-133-5","invalid_format"), ("Vanillin","107-07-3","unknown_cas"),
            ("vanill","121-33-5","unknown_name"), ("C8H8O3","121-33-5","unknown_name"),
            ("Cinnamal","121-33-5","mismatch"), ("Vanillin","000121335","invalid_format")]:
            self.assertEqual(check(dict(name=name,cas=cas))["status"],status)
        self.assertIn("/materials/compare?", self.get("/materials/check?name=Geraniol&cas=106-25-2"))
        self.assertIn("noindex", self.get("/materials/check?name=Nerol&cas=106-25-2"))
        self.assertNotIn("<script>", self.get("/materials/check?name=%3Cscript%3E&cas=106-25-2"))
        self.assertIn('content="index,follow"',self.get("/materials/check"))
        for suffix in ["","?cas=106-25-2", "?cas=106-25-2&name=Nerol&name=Geraniol",
                       "?cas=106-25-2&name=Nerol&extra=1"]:
            self.get("/api/v1/materials/check"+suffix,400)

    @patch("server.db", side_effect=AssertionError("unexpected database lookup"))
    def test_identity_api(self, _db):
        path = "/api/v1/materials/check"
        fields = mcp_api.openapi()["paths"][path]["get"]["parameters"]
        self.assertEqual({p["name"] for p in fields if p["required"]}, {"name","cas"})
        req = Request("/api/mcp")
        for name in ("Geraniol","Nerol","Unknown"):
            mcp_api.handle(req, {"jsonrpc":"2.0","id":1,"method":"tools/call",
                "params":{"name":"check_compound_identity","arguments":dict(name=name,cas="106-25-2")}})
            result = json.loads(json.loads(req.body)["result"]["content"][0]["text"])["data"]
            self.assertEqual(result,json.loads(self.get(path+"?name="+name+"&cas=106-25-2")))
        self.assertIn("/materials/check", self.get("/llms.txt"))

    def test_expanded_reference(self):
        self.assertEqual(sum("survey_page" in r for r in materials.DATA.values()),500)
        self.assertEqual([x["slug"] for x in materials.search("(-)-Limonene")],["l-limonene"])
        self.assertEqual(materials.DATA["d-limonene"]["compare_with"],"l-limonene")
        self.assertEqual(materials.DATA["d-limonene"]["molar_mass_g_mol"],136.238)
        self.assertEqual(materials.search("1,8-Cineole")[0]["cas"], "470-82-6")
        self.assertIn("2016 IFRA Transparency List",self.get("/materials/d-limonene"))
        self.assertIn("Next page",self.get("/materials?family=Ester"))
        self.assertIn("Previous page",self.get("/materials?page=2"))
        self.get("/materials?page=300",404)
        self.get("/materials?family=bad",404)
        self.assertEqual(json.loads(self.get("/api/v1/materials"))["count"],536)
        self.assertEqual(json.loads(self.get("/api/v1/materials?family=Ester"))["count"],materials.FAMILIES['Ester'])

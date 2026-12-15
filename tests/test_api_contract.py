import json
import unittest
from urllib.parse import urlencode
from professional_tools import TOOLS
from server import Handler
from mcp_api import openapi


class Request:
    def __init__(self, path):
        self.path = path
        Handler.route(self)

    def reply(self, status, body, typ="text/html"):
        self.status, self.body = status, body


class Contracts(unittest.TestCase):
    def test_calculations(self):
        spec = openapi()["paths"]
        for key, (_, values) in TOOLS.items():
            path = "/api/v1/calculate/" + key
            params = spec[path]["get"]["parameters"]
            self.assertEqual({p["name"] for p in params if p["required"]}, set(values))
            example = urlencode({p["name"]: p["example"] for p in params})
            self.assertTrue(json.loads(Request(path+"?"+example).body)["result"])
            first = next(iter(values))
            for query in ["", example+"&bogus=1", example+"&"+first+"=3",
                          example.split("&",1)[1], example+"&"+first+"=", urlencode(dict(values, **{first:"NaN"}))]:
                r = Request(path+"?"+query)
                self.assertEqual(r.status, 400, path)
                self.assertIsNone(json.loads(r.body)["result"])
        prefix = "/api/v1/calculate/finished-load?finished_g=1234&"
        self.assertIn("percentage", Request(prefix+"percentage=7").body)
        self.assertEqual(json.loads(Request(prefix+"percent=7").body)["result"]["fragrance_g"],"86.3800")
        self.assertNotIn("<h2>Results", Request("/calculators/finished-load?utm_source=demo").body)

    def test_contracts_and_routes(self):
        for entry in openapi()["paths"].values():
            for response in entry["get"]["responses"].values():
                self.assertIn("schema",response["content"]["application/json"])
        for url in ["/guides/archive/ifra-certificate","/api/v1/guide/extra/ifra-certificate",
                    "/calculators/archive/finished-load","/api/v1/calculate/extra/unit-price"]:
            self.assertEqual(Request(url).status,404)

    def test_material_pages(self):
        from materials import DATA
        found = []
        for page in range(1,25):
            data = json.loads(Request("/api/v2/materials?page="+str(page)).body)
            self.assertLessEqual(len(data["materials"]),24)
            found.extend(row["slug"] for row in data["materials"])
            if not data["has_more"]:
                break
        self.assertEqual(found,list(DATA))
        self.assertEqual(Request("/api/v2/materials?page=0").status,400)

import json
from io import BytesIO
from unittest import TestCase
from server import Handler, VERSIONS


class Request:
    def __init__(self, path, tag=None, method="GET"):
        self.path, self.command = path,method
        self.headers = {"If-None-Match":tag} if tag else {}
        self.out = {}
        self.wfile = BytesIO()
        Handler.route(self)

    def send_response(self,status):
        self.status = status

    def send_header(self,k,v):
        self.out[k] = v

    def end_headers(self):
        pass

    def reply(self,*args):
        Handler.reply(self,*args)


class HttpTests(TestCase):
    def test_revalidation(self):
        for path in ["/style.css","/guides","/art/mark.svg",*VERSIONS.values()]:
            response = Request(path)
            self.assertEqual(response.status,200)
            self.assertEqual("immutable" in response.out["Cache-Control"],path in VERSIONS.values())
            tag = response.out["ETag"]
            repeated = Request(path,tag)
            self.assertEqual(repeated.status,304)
            self.assertEqual(repeated.wfile.getvalue(),b"")
            self.assertEqual(Request(path,method="HEAD").wfile.getvalue(),b"")
        self.assertNotIn("ETag",Request("/submit").out)

    def test_errors(self):
        for path in ["/api/v1/guide/missing","/api/v2/missing","/api/v1/unknown","/api/v1/glossary/missing"]:
            r = Request(path)
            self.assertEqual(r.status,404)
            self.assertIn("error",json.loads(r.wfile.getvalue()))
        for path in ["/guides/missing","/glossary/missing"]:
            r = Request(path)
            self.assertEqual(r.status,404)
            self.assertIn(b"Search the library",r.wfile.getvalue())
        self.assertEqual(Request("/fragrances?country=AE").status,308)
        self.assertTrue(Request("/countries").out["Location"].endswith("/country-directory"))

class ReleaseTests(TestCase):
    def test_release_contract(self):
        from scripts.check_public_release import verify
        from unittest.mock import patch

        def local(origin,path,expected):
            response = Request(path)
            self.assertEqual(response.status,expected,path)
            return response.wfile.getvalue().decode()

        with patch("server.db") as db:
            cursor = db.return_value.__enter__.return_value.execute.return_value
            cursor.fetchall.return_value = []
            cursor.fetchone.return_value = None
            self.assertEqual(verify("",local)["status"],"pass")
        with self.assertRaisesRegex(ValueError,"root-level"):
            verify("",lambda *args:"<sitemapindex/>")

class AuditQueries(TestCase):
    def test_all_audited_queries(self):
        from unittest.mock import patch
        from urllib.parse import quote_plus
        import re
        from server import SITE

        search = {
            "materials/geraniol":["106-24-1","CAS 106-24-1","geraniol"],
            "guides/ifra-certificate":["IFRA certificate"],
            "glossary/fragrance-oil":["What is fragrance oil?","fragrance oil","fragrance oils"],
            "guides/oud-and-agarwood":["oud","oudh","agarwood"],
            "glossary/essential-oil":["essential oil"],
            "glossary/fragrance-load":["fragrance load"],
            "guides/candle-trial":["fragrance oil for candles"],
            "sourcing/ae":["fragrance oil suppliers in Dubai"],
            "guides/fine-fragrance-oil-trials":["how to make perfume"],
            "materials/vanillin":["vanillin"],
            "guides/white-musk":["white musk"]
        }
        answers = {
            "guides/ifra-certificate":["How do I read an IFRA certificate?"],
            "guides/what-is-ifra":["IFRA","What is IFRA?"],
            "glossary/fragrance-oil":["What is fragrance oil?","fragrance oil"],
            "materials/geraniol":["geraniol","What is geraniol?","What is the CAS number for geraniol?"],
            "guides/fragrance-oil-vs-essential-oil":["What is the difference between fragrance oil and essential oil?"],
            "materials/vanillin":["What is vanillin?","vanillin"],
            "guides/oud-and-agarwood":["oud"]
        }
        with patch("server.listing",return_value=[]):
            for surface, cases in [("search",search),("answers",answers)]:
                for expected, queries in cases.items():
                    for q in queries:
                        page = Request("/"+surface+"?q="+quote_plus(q))
                        body = page.wfile.getvalue().decode().split("<main ",1)[1].split("</main>",1)[0]
                        urls = re.findall('href="(/(?:guides|materials|sourcing|glossary)/[^"]+)"',body.replace(SITE,""))
                        self.assertEqual(urls[0],"/"+expected,q)
                        if "Dubai" in q:
                            self.assertIn("No published business records",body)

    def test_log_has_no_query(self):
        from unittest.mock import patch
        with patch("builtins.print") as emit:
            req = Request("/answers?q=privatequeryxyz")
            Handler.log_request(req,200)
            row=emit.call_args.args[0]
            self.assertNotIn("privatequeryxyz",row)
            self.assertEqual(json.loads(row)["retrieval"],"empty")

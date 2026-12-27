import unittest
import json
from unittest.mock import Mock
from materials import DATA, BY_STRUCTURE, REFERENCE_ROOT, reference_record, get
from identity_check import parse_cas, check


class ExportTest(unittest.TestCase):
    def test_identity_and_aliases(self):
        self.assertEqual(len(DATA), len(BY_STRUCTURE))
        self.assertEqual(len(DATA),len({r["cas"] for r in DATA.values()}))
        for r in DATA.values():
            self.assertEqual(parse_cas(r["cas"]), (r["cas"], None))
            self.assertIn(r["compare_with"], DATA)
            for name in [r["name"], *r["aliases"]]:
                if len(name)<=150:
                    self.assertEqual(check(dict(name=name,cas=r["cas"]))["status"],"match",name)
            handler = Mock()
            self.assertTrue(get(handler,REFERENCE_ROOT+r["inchikey"],{}))
            code, body, mime = handler.reply.call_args.args
            self.assertEqual((code,mime),(200,"application/json"))
            self.assertEqual(json.loads(body),reference_record(r))

    def test_revision_and_scope(self):
        r=DATA["vanillin"]
        base=reference_record(r)
        self.assertNotIn("private",reference_record(dict(r,private="hidden")))
        self.assertEqual(base,reference_record(dict(reversed(list(r.items())))))
        changed=reference_record(dict(r,name="Renamed"))
        self.assertEqual(base["reference_url"],changed["reference_url"])
        self.assertNotEqual(base["revision"],changed["revision"])

    def test_bad_queries(self):
        for key,params,status in [("missing",{},404),("vanillin",{"q":["x"]},400)]:
            handler=Mock()
            self.assertTrue(get(handler,REFERENCE_ROOT+key,params))
            self.assertEqual(handler.reply.call_args.args[0], status)

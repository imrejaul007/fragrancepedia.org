import unittest, json, hashlib
from datetime import date
from unittest.mock import Mock, patch
from editorial_gate import payload_digest, receipt_issues
from record_ops import save_rows, transition

def fixture(**kw):
    return {"slug":"synthetic-review-fixture","kind":"encyclopedia","title":"Fixture",
            "summary":"Synthetic only","body":"Synthetic reference text", "country_code":"",
            "source_url":"https://example.org/source","source_title":"Fixture source",
            "public_data":{}, **kw}

def receipt(row):
    return dict(site="fragrancepedia.org",locale="en",slug=row["slug"],kind=row["kind"],
                status="reviewed",confirmed_qualified_review=True,payload_sha256=payload_digest([row]),
                named_editor="TEST FIXTURE ONLY",private_evidence_reference="fixture-not-real",
                review_scope="Synthetic test only",private_evidence_sha256=hashlib.sha256(b"fixture").hexdigest(),
                reviewed_on="2000-01-01",rights_confirmed=True,affiliation_disclosure_checked=True)

class EditorialGateTests(unittest.TestCase):
    def conn(self,row):
        c=Mock()
        c.execute.return_value.fetchone.side_effect=[row]+([{"present":False}] if row["editorial_review_required"] and row["status"]=="draft" else [])+[{"id":7,"snapshot":{"id":7}}]
        return c

    def test_intake_marks_draft_and_rejects_unsafe_kind_pre_db(self):
        with patch("record_ops.db") as db:
            with self.assertRaises(ValueError):save_rows([fixture(kind="buyers")],"fixture",editorial=True)
            db.assert_not_called()
            cx=db.return_value.__enter__.return_value
            cx.execute.return_value.fetchone.return_value={"id":7,"snapshot":{"status":"draft"}}
            save_rows([fixture()],"fixture",editorial=True)
            sql,args=cx.execute.call_args_list[0].args
            self.assertIn("editorial_review_required",sql)
            self.assertNotIn("status",sql)
            self.assertIs(args[-1],True)

    def test_receipt_mutation_and_scope(self):
        row=fixture()
        r=receipt(row)
        self.assertEqual(receipt_issues(row,r),[])
        for field,value in (("locale","ar"),("site","other.example"),("kind","ingredients"),
             ("slug","different"),("rights_confirmed",False),("affiliation_disclosure_checked",False),
             ("named_editor"," "),("review_scope",""),("private_evidence_reference",""),
             ("private_evidence_sha256","a"*64),("confirmed_qualified_review",False),
             ("reviewed_on","9999-01-01"),("status","draft")):
            with self.subTest(field=field):
                self.assertTrue(receipt_issues(row,r|{field:value}))
        for field in ("title","summary","body","source_title"):
            with self.subTest(mutation=field):
                self.assertIn("Content differs",receipt_issues(row|{field:"Different"},r))

    def test_gated_publish_fails_closed_and_legacy_unchanged(self):
        row=fixture(status="draft",editorial_review_required=True)
        for proof,attest in [(None,False),(None,True),(receipt(row),False),
                             (receipt(row)|{"payload_sha256":"0"*64},True)]:
            c=self.conn(row)
            with self.assertRaises(ValueError):
                transition(row["slug"],"test operator","publish",connection=c,
                           editorial_receipt=proof,operator_attested=attest)
            self.assertEqual(c.execute.call_count,1)
        c=self.conn(row|{"editorial_review_required":False})
        transition(row["slug"],"legacy actor","publish",connection=c)
        self.assertEqual(c.execute.call_args_list[1].args[1][:2],("legacy actor",None))

    def test_fixture_publish_only_binds_exact_row_and_audit_minimal(self):
        row=fixture(status="draft",editorial_review_required=True)
        c=self.conn(row);r=receipt(row)
        transition(row["slug"],"operator","publish",connection=c,editorial_receipt=r,operator_attested=True)
        self.assertIn("FOR UPDATE",c.execute.call_args_list[0].args[0])
        self.assertEqual(c.execute.call_args_list[2].args[1][:2],(r["named_editor"],r["reviewed_on"]))
        audit=json.loads(c.execute.call_args_list[3].args[1][-1])
        self.assertEqual(audit["editorial_receipt_digest"],r["payload_sha256"])
        self.assertNotIn(r["private_evidence_reference"],str(audit))
        self.assertEqual(c.execute.call_args_list[3].args[1][1],"operator")
        changed=self.conn(row|{"body":"edited"})
        with self.assertRaises(ValueError):
            transition(row["slug"],"operator","publish",connection=changed,editorial_receipt=r,operator_attested=True)
        self.assertEqual(changed.execute.call_count,1)

    def test_linked_content_is_not_covered_by_receipt(self):
        row=fixture(status="draft",editorial_review_required=True)
        c=self.conn(row)
        c.execute.return_value.fetchone.side_effect=[row,{"present":True}]
        with self.assertRaisesRegex(ValueError,"Linked content"):
            transition(row["slug"],"operator","publish",connection=c,editorial_receipt=receipt(row),operator_attested=True)
        self.assertEqual(c.execute.call_count,2)

    def test_draft_withdraw_reopen_flag_not_overwritten(self):
        row=fixture(status="withdrawn",editorial_review_required=True)
        c=self.conn(row)
        transition(row["slug"],"operator","reopen",connection=c)
        self.assertNotIn("editorial_review_required",c.execute.call_args_list[1].args[0])

import json
import unittest
from unittest.mock import patch
from trade_pilot import SCOPE, query
from trade_review import audit, run


def batch(year, value, weight=500, flow="M", code=784, **fields):
    row = dict(typeCode="C", freqCode="A", reporterCode=code, flowCode=flow,
               partnerCode=0, partner2Code=0, customsCode="C00", motCode=0,
               mosCode="0", refYear=year, period=str(year), cmdCode="330290",
               classificationCode="H6", isOriginalClassification=True,
               primaryValue=value, netWgt=weight)
    row.update(fields)
    rows = [] if value == "absent" else [row]
    ref = [dict(reporterCodeIsoAlpha3="ARE", reporterCode=code, isGroup=False)]
    payload = dict(scope=SCOPE, labels=["ARE"], year=year, flow=flow, reference=ref,
                   response=dict(count=len(rows), data=rows))
    return dict(id=year+100, payload=payload, source_url=query(year, flow, [str(code)]))


class AuditTests(unittest.TestCase):
    def test_estimates_and_gaps(self):
        rows = [batch(2024, 820014, None, isReported=False, isAggregate=True),
                batch(2023, 100000, 0, isNetWgtEstimated=True)]
        report = audit(rows, details=True)
        self.assertEqual(report["checks"], 498)
        self.assertEqual(report["eligibility"], {"pending_review": 2, "unfetched": 496})
        for flag in ["not_reported", "estimated_weight", "missing_weight", "aggregate",
                     "zero_weight", "value_large_change"]:
            self.assertEqual(report["flags"][flag], 1)
        for private in ["820014", "primaryValue", "payload", "source_url", "netWgt"]:
            self.assertNotIn(private, json.dumps(report))

    def test_revision_and_earlier_context(self):
        rows = [batch(2024, "absent"), batch(2024, 0), batch(2025, 100)]
        report = audit(rows, "ARE", flow="M")
        self.assertEqual(report["eligibility"]["absent"], 1)
        self.assertEqual(report["flags"]["no_prior_match"], 1)
        self.assertNotIn("worklist", report)
        result = audit(rows[1:], "ARE", year=2025, flow="M")
        self.assertEqual(result["checks"], 1)
        self.assertEqual(result["flags"]["value_from_zero"], 1)

    def test_no_cross_flow_year_or_territory(self):
        for prior in [batch(2023, 100), batch(2024, 100, flow="X"),
                      batch(2024, 100, classificationCode="H5"), batch(2024, 100, code=785)]:
            report = audit([batch(2025, 1), prior], year=2025, flow="M")
            self.assertNotIn("value_large_change", report["flags"])
        self.assertIn("reporter_changed", report["flags"])

    def test_invalid(self):
        with self.assertRaises(ValueError):
            audit([], "ZZZ")
        with self.assertRaises(ValueError):
            audit([batch(2023, 1, partnerCode=1)])

    @patch("server.db")
    def test_read_only(self, db):
        execute = db.return_value.__enter__.return_value.execute
        execute.return_value.fetchone.return_value = {"name": "fragrancepedia"}
        self.assertEqual(run()["eligibility"], {"unfetched": 498})
        self.assertEqual(execute.call_args_list[0].args, ("SET TRANSACTION READ ONLY",))
        execute.return_value.fetchone.return_value = {"name": "other"}
        with self.assertRaises(RuntimeError):
            run()

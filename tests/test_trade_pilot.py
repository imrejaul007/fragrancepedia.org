import unittest
from trade_pilot import inspect_snapshot, query, mapping, plan, SCOPE


class PilotTests(unittest.TestCase):
    def setUp(self):
        self.row = dict(cmdCode="330290", typeCode="C", freqCode="A", partnerCode=0,
                        partner2Code=0, motCode=0, mosCode="0", customsCode="C00",
                        flowCode="M", reporterCode=842, reporterISO=None, refYear=2024,
                        period="2024", classificationCode="H6", isOriginalClassification=True,
                        netWgt=None, primaryValue=0, isAggregate=True)
        self.ref = [dict(reporterCodeIsoAlpha3=iso, reporterCode=n, isGroup=False)
                    for iso, n in (("USA", 842), ("ARE", 784))]
        self.bundle = dict(scope=SCOPE, labels=["USA", "ARE"], reference=self.ref,
                           year=2024, flow="M", response=dict(count=1, data=[self.row]))
        self.url = query(2024, "M", {"842": "USA", "784": "ARE"})

    def test_complete(self):
        self.assertEqual(sum(map(len, plan().values())), 498)

    def test_zero_missing_and_raw_preservation(self):
        rows, status = inspect_snapshot(self.url, self.bundle)
        self.assertEqual(status, {"ARE": "absent", "USA": "pending_review"})
        self.assertEqual(rows[0]["reporterISO"], "USA")
        self.assertIsNone(self.row["reporterISO"])
        self.assertIsNone(rows[0]["netWgt"])
        self.assertEqual(rows[0]["primaryValue"], 0)

    def test_dimensions(self):
        for k, value in dict(period="2025", refYear=2025, flowCode="X", typeCode="S",
                             partnerCode=1, partner2Code=1, motCode=1, mosCode="1",
                             customsCode="C01", freqCode="M", cmdCode="330210",
                             reporterCode=840, reporterISO="ARE").items():
            with self.subTest(k=k), self.assertRaises(ValueError):
                inspect_snapshot(self.url, dict(self.bundle,
                    response=dict(count=1, data=[dict(self.row, **{k:value})])))
        with self.assertRaises(ValueError):
            inspect_snapshot(self.url.replace("2024","2023"), self.bundle)

    def test_rejected_responses(self):
        for bad in [dict(data=[], count=1), dict(error="API error", data=[], count=0),
                    dict(data=[self.row]*2, count=2), dict(data=[self.row]*500, count=500)]:
            with self.assertRaises(ValueError):
                inspect_snapshot(self.url, dict(self.bundle, response=bad))

    def test_holds(self):
        for invalid in [dict(classificationCode="H5"), dict(isOriginalClassification=False),
                        dict(primaryValue=None), dict(netWgt=-1), dict(primaryValue="NaN")]:
            bundle = dict(self.bundle, response=dict(count=1, data=[dict(self.row, **invalid)]))
            self.assertFalse(inspect_snapshot(self.url, bundle)[0])

    def test_ambiguous_and_expired(self):
        for ref in [self.ref + [dict(self.ref[0], reporterCode=840)],
                    [dict(self.ref[0],isGroup=True)],
                    [dict(self.ref[0],entryExpiredDate="2022-01-01")]]:
            with self.assertRaises(ValueError):
                mapping(ref, 2024, {"USA"})

    def test_coverage_prefers_latest_and_distinguishes_missing(self):
        from trade_coverage import report
        latest = dict(self.bundle, response=dict(count=0, data=[]))
        batches = [dict(source_url=self.url, payload=p) for p in (latest, self.bundle)]
        summary = report(batches)
        self.assertEqual(summary["totals"], {"absent": 2, "unfetched": 496})
        self.assertEqual(report(batches, "USA")["checks"], 6)
        self.assertNotIn("primaryValue", str(summary))

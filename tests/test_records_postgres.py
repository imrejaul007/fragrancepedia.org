"""Set FP_TEST_DSN to a disposable PostgreSQL instance for integration tests."""
from contextlib import nullcontext
import os
import unittest
from unittest.mock import patch

@unittest.skipUnless(os.getenv("FP_TEST_DSN"), "requires a disposable PostgreSQL database")
class PublishedRecords(unittest.TestCase):
    def setUp(self):
        import psycopg
        from psycopg.rows import dict_row
        import server
        self.server = server
        conn = psycopg.connect(os.environ["FP_TEST_DSN"], row_factory=dict_row)
        self.addCleanup(conn.close)
        self.addCleanup(conn.rollback)
        conn.execute("""CREATE TEMP TABLE records (
            id int, slug text, kind text, title text, summary text, body text,
            country_code text, source_url text, source_title text, evidence_status text,
            reviewer text, reviewed_at timestamp, updated_at timestamp, status text, private_note text
        ) ON COMMIT DROP""")
        conn.execute("""INSERT INTO pg_temp.records
          (id,slug,kind,title,summary,body,country_code,status,private_note)
          SELECT n, 'item-'||n, 'brands', 'Iris', 'Floral',
          CASE WHEN n=1 THEN NULL ELSE 'Sample' END,
          CASE WHEN n=2 THEN 'FR' ELSE 'AE' END,
          CASE WHEN n=0 THEN 'draft' ELSE 'published' END, 'internal'
          FROM generate_series(0,26) n""")
        self.enterContext(patch.object(server, "db", lambda: nullcontext(conn)))

    def test_search_includes_titles_with_missing_body(self):
        self.assertEqual(self.server.listing(q="Iris")[0]["id"], 1)

    def test_country_and_kind(self):
        self.assertEqual([r["id"] for r in self.server.listing("brands", "Floral", "FR")], [2])
        self.assertEqual(self.server.listing("buyers"), [])

    def test_pagination_lookahead(self):
        first = self.server.listing()
        second = self.server.listing(page=2)
        self.assertEqual(len(first), 25)
        self.assertEqual(first[-1], second[0])
        self.assertEqual([r["id"] for r in first[:24]+second], list(range(1,27)))

    def test_only_public_fields_and_rows(self):
        self.assertIsNone(self.server.details("brands", "item-0"))
        self.assertNotIn("private_note", self.server.details("brands", "item-1"))
        self.assertNotIn("private_note", self.server.listing()[0])

    def test_market_coverage_ignores_drafts_and_missing_reviews(self):
        from market_coverage import snapshot
        with self.server.db() as connection:
            rows = snapshot(connection, [("AE", "United Arab Emirates"), ("FR", "France"), ("US", "United States")])
        self.assertEqual([row["published"] for row in rows], [25, 1, 0])
        self.assertIsNone(rows[-1]["directory"])
        self.assertTrue(all(row["latest_review"] is None for row in rows))

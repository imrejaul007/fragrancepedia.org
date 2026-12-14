"""Validate and optionally stage product-type candidates; never publish."""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "product-type-drafts-2026-12-14.json"
KINDS = {"encyclopedia", "fragrances", "ingredients", "packaging", "equipment", "applications"}

def load():
    rows = json.loads(DATA.read_text(encoding="utf-8"))
    if not isinstance(rows, list) or not 1 <= len(rows) <= 1000:
        raise ValueError("Invalid batch size")
    seen = set()
    for row in rows:
        slug = row["slug"]
        if not re.fullmatch(r"type-[a-z0-9]+(?:-[a-z0-9]+)*", slug) or len(slug) > 160 or slug in seen:
            raise ValueError("Duplicate or invalid slug: " + slug)
        seen.add(slug)
        if row["kind"] not in KINDS or not row["title"] or not row["summary"] or not row["body"]:
            raise ValueError("Invalid classification: " + slug)
        if row.get("status") or row.get("reviewer") or row.get("reviewed_at"):
            raise ValueError("Candidates must remain unreviewed")
        if not row["source_url"].startswith("https://aromasouq.shop/"):
            raise ValueError("Unexpected discovery provenance")
        if set(row["public_data"]) != {"limitations"}:
            raise ValueError("Unexpected public data")
    return rows

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--execute", action="store_true")
    p.add_argument("--actor")
    a = p.parse_args()
    rows = load()
    if not a.execute:
        print(json.dumps({"validated": len(rows), "imported": 0, "published": 0}))
        return
    if not a.actor or not a.actor.strip():
        p.error("--execute requires --actor")
    import sys
    sys.path.insert(0, str(ROOT))
    from server import db
    from record_ops import clean_record, save_rows
    cleaned = [clean_record(row) for row in rows]
    with db() as c:
        existing = {r["slug"] for r in c.execute("SELECT slug FROM records").fetchall()}
    pending = [r for r in cleaned if r["slug"] not in existing]
    if pending:
        save_rows(pending, a.actor.strip())
    print(json.dumps({"validated": len(rows), "imported": len(pending), "existing_slugs_skipped": len(rows)-len(pending), "published": 0}))

if __name__ == "__main__":
    main()

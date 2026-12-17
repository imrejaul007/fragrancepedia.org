"""Validate the language pack offline or stage new translations without replacing existing work."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from localization import LOCALES, audit
from server import db


def validate():
    data = json.loads((ROOT / "data/supplier-checklist-translations.json").read_text())
    from scripts.editorial_release import changes
    source = next(after for _, after in changes() if after["slug"] == "supplier-document-checklist")
    expected = {key:source[key] for key in ("slug", "kind", "title", "summary", "body", "source_url", "source_title")}
    if data["source"] != expected:
        raise ValueError("Source changed. Review translations again.")
    if set(data["translations"]) != set(LOCALES):
        raise ValueError("Translation set differs from configured languages")
    checks=json.loads((ROOT/"data/checklist-review.json").read_text())
    if set(checks)!=set(LOCALES):
        raise ValueError("Incomplete editorial checks")
    for locale,fields in data["translations"].items():
        review=checks[locale]
        digest=hashlib.sha256(json.dumps([expected,fields],sort_keys=True).encode()).hexdigest()
        if digest!=review["sha256"]:
            raise ValueError("Checklist changed. Repeat source comparison for "+locale)
        parts=fields["body"].split("\n\n")
        if len(parts)!=3 or len(review["anchors"])!=3 or any(
                not term or term not in parts[i] for i,term in enumerate(review["anchors"])):
            raise ValueError("Missing lot, independent verification or minimum order in "+locale)
        for name, size in (("title",240),("summary",2000),("body",60000)):
            if not fields[name].strip() or len(fields[name]) > size:
                raise ValueError("Invalid translation field")
    return data


def stage(actor):
    if not actor.strip():
        raise ValueError("Named importer required")
    pack = validate()
    source = pack["source"]
    count = 0
    with db() as conn:
        row = conn.execute("""SELECT id, updated_at, kind, title, summary, body, source_title, source_url
            FROM records WHERE slug=%s AND status='published' FOR SHARE""", (source["slug"],)).fetchone()
        if not row or any(row[key] != value for key, value in source.items() if key != "slug"):
            raise ValueError("A matching published English source is required")
        for lang, entry in pack["translations"].items():
            added = conn.execute("""INSERT INTO translations
                (record_id, locale, title, summary, body, base_updated_at, translator, status)
                VALUES (%s,%s,%s,%s,%s,%s,%s,'draft')
                ON CONFLICT(record_id,locale) DO NOTHING RETURNING record_id""",
                (row["id"],lang,entry["title"],entry["summary"],entry["body"],
                 row["updated_at"],actor.strip())).fetchone()
            if added:
                audit(conn,row["id"],lang,actor.strip(),"draft")
                count += 1
    return {"staged":count,"skipped":len(LOCALES)-count,"published":0}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage-as", help="Record the named operator and stage machine-assisted drafts")
    args = parser.parse_args()
    print(json.dumps(stage(args.stage_as) if args.stage_as is not None else
                     {"validated":len(validate()["translations"]), "writes":0}))

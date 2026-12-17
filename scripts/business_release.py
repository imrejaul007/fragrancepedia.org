"""Apply the 17 December catalogue review only to exact, unlinked starter drafts."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from record_ops import clean_record, edit_draft, transition
from server import db

ACTOR = "OpenAI Codex (AI catalogue and company source review)"
NOTE = ("Catalogue and corporate references checked on 17 December 2026. "
        "The country tag identifies a documented business presence. Factory origin, availability, "
        "performance, payment reliability and commercial relationships require separate confirmation.")


def read(name):
    return json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))


def entries():
    starter = read("supplier-candidates.json") + read("industry-source-drafts.json")
    index = {x["slug"]: x for x in starter if x["kind"] in ("suppliers", "manufacturers")}
    edits = read("business-release.json")
    if len(edits) != 18 or {x["slug"] for x in edits} != set(index):
        raise ValueError("Unexpected catalogue scope")
    for change in edits:
        old = index[change["slug"]]
        digest = hashlib.sha256(json.dumps(old, sort_keys=True).encode()).hexdigest()
        if digest != change["original_sha256"]:
            raise ValueError("Original business draft changed")
        prior = clean_record(old)
        public = dict(website=prior["public_data"]["website"], applications=change["applications"],
                      limitations=NOTE, business_type="Catalogue supplier" if prior["kind"] == "suppliers"
                      else "Fragrance industry group")
        if change.get("legal_name"):
            public["legal_name"] = change["legal_name"]
        row = dict(prior, public_data=public, summary=change["summary"], body=change["body"],
                   country_code=change["country_code"])
        if "catalogue" in change:
            row.update(source_url=change["catalogue"]["url"], source_title=change["catalogue"]["title"])
        if not change["refs"] or len(change["body"]) < 150:
            raise ValueError("Incomplete evidence")
        for ref in change["refs"]:
            url = urlsplit(ref["url"])
            if url.scheme != "https" or not url.hostname or url.username or url.password or not ref["claim"]:
                raise ValueError("Missing or invalid source")
        yield prior, clean_record(row), change["refs"]


def release(conn, apply=False):
    result = {"eligible": [], "published": [], "held": [], "unchanged": []}
    for before, after, refs in entries():
        slug = before["slug"]
        row = conn.execute("""SELECT id, status, slug, kind, title, summary, body, country_code,
            source_url, source_title, public_data FROM records WHERE slug=%s FOR UPDATE""",
            (slug,)).fetchone()
        if row and row["status"] == "published" and clean_record(row) == after:
            result["unchanged"].append(slug)
            continue
        if (not row or row["status"] != "draft" or row["public_data"] != before["public_data"]
                or clean_record(row) != before):
            result["held"].append(slug)
            continue
        linked = conn.execute("""SELECT EXISTS (SELECT 1 FROM documents WHERE record_id=%s)
            OR EXISTS (SELECT 1 FROM record_sources WHERE record_id=%s)
            OR EXISTS (SELECT 1 FROM record_relations WHERE source_id=%s OR target_id=%s)
            OR EXISTS (SELECT 1 FROM translations WHERE record_id=%s)
            OR EXISTS (SELECT 1 FROM profile_claims WHERE record_id=%s)
            OR EXISTS (SELECT 1 FROM profile_suggestions WHERE record_id=%s) AS present""",
            (row["id"],)*7).fetchone()
        if linked["present"]:
            result["held"].append(slug)
            continue
        result["eligible"].append(slug)
        if apply:
            edit_draft(after, ACTOR, connection=conn)
            for ref in refs:
                conn.execute("""INSERT INTO record_sources(record_id, url, title, publisher, license, claim)
                    VALUES (%s, %s, %s, %s, %s, %s)""",
                    (row["id"], ref["url"], ref["title"], urlsplit(ref["url"]).hostname,
                     "External reference only. Original commentary.", ref["claim"]))
            transition(slug, ACTOR, "publish", connection=conn)
            result["published"].append(slug)
    if apply and result["held"]:
        raise ValueError("Release cancelled. Held profiles: " + ", ".join(result["held"]))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    with db() as connection:
        outcome = release(connection, parser.parse_args().apply)
    print(json.dumps({k: len(v) for k, v in outcome.items()}, sort_keys=True))
    if outcome["held"]:
        print("Held", ", ".join(outcome["held"]))

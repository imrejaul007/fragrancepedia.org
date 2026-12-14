"""Apply the exact, reviewed editorial release atomically. Default to a dry run."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from server import db
from record_ops import clean_record, edit_draft, transition

ACTOR = "OpenAI Codex (AI source review)"
KINDS = {'documentation', 'applications', 'encyclopedia', 'chemicals', 'ingredients', 'market-intelligence', 'regulations'}


def changes():
    base = json.loads((ROOT / "data/research-drafts.json").read_text())
    edited = json.loads((ROOT / "data/editorial-release.json").read_text())
    index = {v['slug']:v for v in base}
    if len(edited) != 14 or len({v['slug'] for v in edited}) != 14 or len(index)!=14:
        raise ValueError("Unexpected release size")
    for row in edited:
        before = index[row['slug']]
        if row['kind'] != before['kind'] or row['kind'] not in KINDS:
            raise ValueError("Unexpected department")
        if row['original_sha256'] != hashlib.sha256(json.dumps(before,sort_keys=True).encode()).hexdigest():
            raise ValueError("Original draft changed")
        yield clean_record(before),clean_record(row)


def release(c, apply=False):
    result = {'eligible':0, 'published_now':0, 'unchanged':0, 'held':[]}
    for before, after in changes():
        slug = before['slug']
        row = c.execute("""SELECT id, status, slug, kind, title, summary, body, country_code,
                           source_url, source_title, public_data FROM records WHERE slug=%s FOR UPDATE""",
                        (slug,)).fetchone()
        if not row or row['public_data'] != before['public_data']:
            result['held'].append(slug)
            continue
        if row['status']=='published' and clean_record(row)==after:
            result['unchanged']+=1
            continue
        if row['status']!='draft' or clean_record(row)!=before:
            result['held'].append(slug)
            continue
        linked=c.execute("""SELECT EXISTS (SELECT 1 FROM documents WHERE record_id=%s)
            OR EXISTS (SELECT 1 FROM record_sources WHERE record_id=%s)
            OR EXISTS (SELECT 1 FROM record_relations WHERE source_id=%s OR target_id=%s)
            OR EXISTS (SELECT 1 FROM translations WHERE record_id=%s) AS present""",
            (row['id'],)*5).fetchone()
        if linked['present']:
            result['held'].append(slug)
            continue
        result['eligible']+=1
        if apply:
            edit_draft(after, ACTOR, connection=c)
            transition(slug, ACTOR, "publish", connection=c)
            result['published_now']+=1
    return result


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--apply', action='store_true')
    with db() as c:
        result=release(c,parser.parse_args().apply)
    print(json.dumps(result))

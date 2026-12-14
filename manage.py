import argparse,json,re
from pathlib import Path
from server import db
from content import SECTIONS
def migrate():
    with db() as c:
        c.execute("CREATE TABLE IF NOT EXISTS schema_migrations (name text PRIMARY KEY, applied_at timestamptz NOT NULL DEFAULT now())")
        c.execute("SELECT pg_advisory_xact_lock(8360271)")
        for p in sorted(Path("db").glob("*.sql")):
            if not c.execute("SELECT 1 FROM schema_migrations WHERE name=%s",(p.name,)).fetchone():
                c.execute(p.read_text());c.execute("INSERT INTO schema_migrations(name) VALUES (%s)",(p.name,))
def ingest(path,actor):
    from record_ops import parse_import,save_rows
    rows=parse_import(Path(path).read_bytes(),Path(path).suffix.lower().lstrip("."))
    return save_rows(rows,actor)
    rows=json.loads(Path(path).read_text())
    if not isinstance(rows,list):raise ValueError("Expected JSON array")
    with db() as c:
        for r in rows:
            if r["kind"] not in SECTIONS:raise ValueError("Unknown record kind")
            # New imports are ALWAYS drafts; no fabricated review, consent or verification flags.
            row=c.execute("""INSERT INTO records(slug,kind,title,summary,body,country_code,source_url,source_title)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id,to_jsonb(records) AS snapshot""",
            (r["slug"],r["kind"],r["title"],r["summary"],r.get("body",""),r.get("country_code"),r["source_url"],r["source_title"])).fetchone()
            c.execute("INSERT INTO revisions(record_id,actor,action,snapshot) VALUES (%s,%s,'import',%s::jsonb)",(row["id"],actor,json.dumps(row["snapshot"],default=str)))
def publish(slug,actor,consent):
    from record_ops import transition
    return transition(slug,actor,"publish",consent)
    with db() as c:
        # Operator must confirm source, permissions, accuracy and buyer consent offline.
        row=c.execute("""UPDATE records SET status='published',evidence_status='source-reviewed',reviewer=%s,reviewed_at=now(),updated_at=now(),public_consent=%s WHERE slug=%s AND status='draft' RETURNING id,to_jsonb(records) AS snapshot""",(actor,consent,slug)).fetchone()
        if not row:raise ValueError("Draft not found")
        c.execute("INSERT INTO revisions(record_id,actor,action,snapshot) VALUES (%s,%s,'publish',%s::jsonb)",(row["id"],actor,json.dumps(row["snapshot"],default=str)))
def withdraw(slug,actor):
    with db() as c:
        row=c.execute("UPDATE records SET status='withdrawn',updated_at=now() WHERE slug=%s AND status='published' RETURNING id,to_jsonb(records) AS snapshot",(slug,)).fetchone()
        if not row:raise ValueError("Published record not found")
        c.execute("INSERT INTO revisions(record_id,actor,action,snapshot) VALUES (%s,%s,'withdraw',%s::jsonb)",(row["id"],actor,json.dumps(row["snapshot"],default=str)))
if __name__=="__main__":
    p=argparse.ArgumentParser();s=p.add_subparsers(dest="cmd",required=True);s.add_parser("migrate")
    i=s.add_parser("import");i.add_argument("path");i.add_argument("--actor",required=True)
    for name in ("publish","withdraw"):
        x=s.add_parser(name);x.add_argument("slug");x.add_argument("--actor",required=True)
        if name=="publish":x.add_argument("--confirm-reviewed",action="store_true",required=True);x.add_argument("--buyer-consent",action="store_true")
    a=p.parse_args()
    if getattr(a,"actor","operator").strip()=="" :p.error("Named actor required")
    if a.cmd=="migrate":migrate()
    elif a.cmd=="import":ingest(a.path,a.actor)
    elif a.cmd=="publish":publish(a.slug,a.actor,a.buyer_consent)
    else:withdraw(a.slug,a.actor)

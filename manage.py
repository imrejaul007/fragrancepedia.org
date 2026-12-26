import argparse
from pathlib import Path
from server import db
def migrate():
    with db() as c:
        c.execute("SELECT pg_advisory_xact_lock(8360271)")
        c.execute("CREATE TABLE IF NOT EXISTS schema_migrations (name text PRIMARY KEY, applied_at timestamptz NOT NULL DEFAULT now())")
        for p in sorted(Path("db").glob("*.sql")):
            if not c.execute("SELECT 1 FROM schema_migrations WHERE name=%s",(p.name,)).fetchone():
                c.execute(p.read_text());c.execute("INSERT INTO schema_migrations(name) VALUES (%s)",(p.name,))
def ingest(path,actor,editorial=False):
    from record_ops import parse_import,save_rows
    p=Path(path);return save_rows(parse_import(p.read_bytes(),p.suffix.lower().lstrip(".")),actor,editorial=editorial)
def publish(slug,actor,consent,proof=None,signed=None,editorial_receipt=None,operator_attested=False):
    from record_ops import transition
    return transition(slug,actor,"publish",consent,proof=proof,signed=signed,editorial_receipt=editorial_receipt,operator_attested=operator_attested)
def withdraw(slug,actor):
    from record_ops import transition
    return transition(slug,actor,"withdraw")
if __name__=="__main__":
    p=argparse.ArgumentParser();s=p.add_subparsers(dest="cmd",required=True);s.add_parser("migrate")
    i=s.add_parser("import");i.add_argument("path");i.add_argument("--actor",required=True);i.add_argument("--editorial-drafts",action="store_true")
    for name in ("publish","withdraw","reopen"):
        x=s.add_parser(name);x.add_argument("slug");x.add_argument("--actor",required=True)
        if name=="publish":x.add_argument("--confirm-reviewed",action="store_true",required=True);x.add_argument("--buyer-consent",action="store_true");x.add_argument("--consent-sha256");x.add_argument("--consent-date");x.add_argument("--editorial-receipt");x.add_argument("--confirm-original-receipt-verified",action="store_true")
    a=p.parse_args()
    if not getattr(a,"actor","operator").strip():p.error("Named actor required")
    if a.cmd=="migrate":migrate()
    elif a.cmd=="import":ingest(a.path,a.actor,a.editorial_drafts)
    elif a.cmd=="publish":
        import json
        receipt=None
        if a.editorial_receipt:
            if not a.confirm_original_receipt_verified:p.error("Verify original private review evidence first")
            receipt=json.loads(Path(a.editorial_receipt).read_text())
        elif a.confirm_original_receipt_verified:p.error("Receipt required")
        publish(a.slug,a.actor,a.buyer_consent,a.consent_sha256,a.consent_date,receipt,a.confirm_original_receipt_verified)
    elif a.cmd=="withdraw":withdraw(a.slug,a.actor)
    else:
        from record_ops import transition
        transition(a.slug,a.actor,"reopen")

import os,sys
from manage import migrate
from server import db
def setup():
    from psycopg import sql
    secret=os.environ["FP_RUNTIME_PASSWORD"]
    if len(secret)<24 or secret==os.environ.get("PGPASSWORD") or secret.startswith("REPLACE_"):
        raise ValueError("Distinct random runtime password of at least 24 characters required")
    migrate()
    with db() as c:
        if not c.execute("SELECT 1 FROM pg_roles WHERE rolname='fp_runtime'").fetchone():
            c.execute("CREATE ROLE fp_runtime LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT")
        c.execute(sql.SQL("ALTER ROLE fp_runtime PASSWORD {}").format(sql.Literal(secret)))
        c.execute("REVOKE CREATE ON SCHEMA public FROM PUBLIC")
        c.execute("GRANT USAGE ON SCHEMA public TO fp_runtime")
        c.execute("GRANT SELECT,INSERT,UPDATE ON records,record_sources,record_relations,documents,inbox,market_observations TO fp_runtime")
        c.execute("GRANT SELECT,INSERT ON revisions,moderation_events TO fp_runtime")
        c.execute("GRANT SELECT ON customer_experiences,supplier_assessments TO fp_runtime")
        c.execute("GRANT SELECT ON staff_accounts TO fp_runtime")
        c.execute("GRANT SELECT ON partner_accounts TO fp_runtime")
        c.execute("GRANT SELECT,INSERT,UPDATE ON trade_rfqs,trade_invites,trade_quotes,trade_messages,trade_events TO fp_runtime")
        c.execute("GRANT SELECT ON translations TO fp_runtime")
        c.execute("GRANT SELECT ON public_trade_indicators TO fp_runtime")
        c.execute("GRANT SELECT,INSERT,UPDATE ON partner_notifications TO fp_runtime")
        c.execute("GRANT INSERT,UPDATE,SELECT ON discovery_queue TO fp_runtime")
        c.execute("GRANT SELECT,INSERT,UPDATE ON profile_claims,profile_suggestions TO fp_runtime")
        c.execute("GRANT INSERT ON profile_claim_events TO fp_runtime")
        c.execute("GRANT SELECT ON public_research_protocols TO fp_runtime")
        c.execute("GRANT SELECT ON schema_migrations TO fp_runtime")
        c.execute("GRANT USAGE,SELECT ON ALL SEQUENCES IN SCHEMA public TO fp_runtime")
if __name__=="__main__":
    if sys.argv[1:]!=["setup"]:raise SystemExit("usage: ops_setup.py setup")
    setup()

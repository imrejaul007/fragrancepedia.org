import json,os,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from server import db
def main():
    expected={p.name for p in Path("db").glob("*.sql")}
    with db() as c:
        applied={r["name"] for r in c.execute("SELECT name FROM schema_migrations").fetchall()}
        if expected-applied:raise RuntimeError("Missing migrations: "+str(expected-applied))
        name=c.execute("SELECT current_database() AS name").fetchone()["name"]
        if name!="fragrancepedia":raise RuntimeError("Wrong database")
        role=c.execute("SELECT rolsuper,rolcreatedb,rolcreaterole FROM pg_roles WHERE rolname='fp_runtime'").fetchone()
        if not role or any(role.values()):raise RuntimeError("Unsafe runtime privileges")
        for table in ("private_evidence","data_import_batches","evidence_access_events","research_protocols","research_samples","research_observations","research_registry_events"):
            if c.execute("SELECT has_table_privilege('fp_runtime',%s,'SELECT') AS ok",(table,)).fetchone()["ok"]:raise RuntimeError("Private table exposed")
        total=c.execute("SELECT count(*) AS n FROM records WHERE status='published'").fetchone()["n"]
    print(json.dumps({"database":name,"migrations":len(applied),"published_records":total,"runtime_role_restricted":True,"private_evidence_access_denied":True}))
if __name__=="__main__":main()

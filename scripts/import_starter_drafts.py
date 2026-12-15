"""Import curated starter data as drafts only. Existing slugs are never overwritten."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from server import db
from record_ops import clean_record,save_rows
def run(actor):
    if not actor.strip():raise ValueError("Named importer required")
    existing=set()
    with db() as c:existing={r["slug"] for r in c.execute("SELECT slug FROM records").fetchall()}
    pending=[];skipped=[]
    for p in ("data/research-drafts.json","data/industry-source-drafts.json","data/supplier-candidates.json"):
        for raw in json.loads(Path(p).read_text()):
            r=clean_record(raw)
            if r["slug"] in existing:skipped.append(r["slug"])
            else:pending.append(r);existing.add(r["slug"])
    if pending:save_rows(pending,actor)
    return {"drafts_imported":len(pending),"existing_slugs_skipped":len(skipped),"published":0}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--actor",required=True);a=p.parse_args();print(json.dumps(run(a.actor)))

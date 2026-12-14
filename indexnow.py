"""Opt-in operator job. Sends only changed public canonical record paths."""
import os,json,argparse
from urllib.parse import urlsplit
from urllib.request import Request,urlopen
from server import db,SITE
from discovery import indexnow_key
def run(dry_run=True):
    key=indexnow_key()
    with db() as c:
        rows=c.execute("SELECT path,changed_at FROM discovery_queue WHERE submitted_at IS NULL ORDER BY changed_at LIMIT 500").fetchall()
    if dry_run:return {"pending":len(rows),"paths":[r["path"] for r in rows]}
    if not key or os.getenv("FP_INDEXNOW_ENABLED")!="1":raise ValueError("IndexNow not enabled or key missing")
    if not rows:return {"submitted":0}
    host=urlsplit(SITE).hostname
    payload={"host":host,"key":key,"keyLocation":SITE+"/"+key+".txt","urlList":[SITE+r["path"] for r in rows]}
    req=Request("https://api.indexnow.org/indexnow",data=json.dumps(payload).encode(),headers={"Content-Type":"application/json"},method="POST")
    with urlopen(req,timeout=20) as r:
        if r.status not in (200,202):raise ValueError("IndexNow rejected batch")
    with db() as c:
        for r in rows:c.execute("UPDATE discovery_queue SET submitted_at=now(),attempts=attempts+1 WHERE path=%s AND changed_at=%s",(r["path"],r["changed_at"]))
    return {"submitted":len(rows)}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--submit",action="store_true");a=p.parse_args();print(json.dumps(run(not a.submit)))

"""Operator-only confidential evidence archive; never accessible through HTTP.
Database/backup encryption and restricted operator access must be configured before use.
"""
import argparse,hashlib,os
from datetime import date
from pathlib import Path
from server import db
def put(path,title,actor,rights,until,slug=None):
    if not all(x.strip() for x in (title,actor,rights)) or until<=date.today():raise ValueError("Metadata and retention deadline required")
    with open(path,"rb") as f:raw=f.read(10_000_001)
    if not raw or len(raw)>10_000_000:raise ValueError("File must be 1–10 MB maximum")
    if raw.startswith(b"%PDF-"):mime="application/pdf"
    elif raw.startswith(b"\x89PNG\r\n\x1a\n"):mime="image/png"
    elif raw.startswith(b"\xff\xd8\xff"):mime="image/jpeg"
    else:raise ValueError("Only PDF, PNG and JPEG accepted; scan files externally")
    digest=hashlib.sha256(raw).hexdigest()
    with db() as c:
        rid=None
        if slug:
            r=c.execute("SELECT id FROM records WHERE slug=%s",(slug,)).fetchone()
            if not r:raise ValueError("Unknown record")
            rid=r["id"]
        id=c.execute("INSERT INTO private_evidence(record_id,title,mime_type,content,sha256,operator,rights_note,retained_until) VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id",(rid,title,mime,raw,digest,actor,rights,until)).fetchone()["id"]
        c.execute("INSERT INTO evidence_access_events(evidence_id,actor,action) VALUES (%s,%s,'stored')",(id,actor))
        return id,digest
def retrieve(id,path,actor):
    if not actor.strip():raise ValueError("Named operator required")
    with db() as c:
        r=c.execute("SELECT content,sha256 FROM private_evidence WHERE id=%s AND retained_until>=CURRENT_DATE",(id,)).fetchone()
        if not r or hashlib.sha256(r["content"]).hexdigest()!=r["sha256"]:raise ValueError("Missing, expired or corrupted evidence")
        c.execute("INSERT INTO evidence_access_events(evidence_id,actor,action) VALUES (%s,%s,'exported')",(id,actor))
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"wb") as f:f.write(r["content"])
def purge(actor,confirm):
    if not actor.strip() or not confirm:raise ValueError("Named operator and explicit confirmation required")
    with db() as c:
        ids=c.execute("DELETE FROM private_evidence WHERE retained_until<CURRENT_DATE RETURNING id").fetchall()
        for r in ids:c.execute("INSERT INTO evidence_access_events(evidence_id,actor,action) VALUES (%s,%s,'retention-purge')",(r["id"],actor))
        return len(ids)
if __name__=="__main__":
    p=argparse.ArgumentParser();s=p.add_subparsers(dest="cmd",required=True)
    x=s.add_parser("put");x.add_argument("path");x.add_argument("--title",required=True);x.add_argument("--rights",required=True);x.add_argument("--until",required=True);x.add_argument("--slug")
    x=s.add_parser("get");x.add_argument("id",type=int);x.add_argument("path")
    x=s.add_parser("purge-expired");x.add_argument("--confirm",action="store_true")
    for x in s.choices.values():x.add_argument("--actor",required=True)
    a=p.parse_args()
    if a.cmd=="put":print(put(a.path,a.title,a.actor,a.rights,date.fromisoformat(a.until),a.slug))
    elif a.cmd=="get":retrieve(a.id,a.path,a.actor)
    else:print("Purged:",purge(a.actor,a.confirm))

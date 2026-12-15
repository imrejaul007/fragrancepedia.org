"""Operator-controlled research registration and read-only public projection.
No generated results, sample measurements or automated scientific certification.
"""
import argparse,json,re
from datetime import datetime
from pathlib import Path
from server import db,e,shell,json_safe,SITE
from urllib.parse import urlencode
def text(v,minlen=1,maxlen=12000):
    v=str(v or "").strip()
    if not minlen<=len(v)<=maxlen:raise ValueError("Missing or invalid field")
    return v
def identity(v):return text(v,2,150)
def event(c,id,actor,action):
    c.execute("INSERT INTO research_registry_events(protocol_id,actor,action) VALUES (%s,%s,%s)",(id,actor,action))
def protocol(c,slug):
    r=c.execute("SELECT * FROM research_protocols WHERE slug=%s FOR UPDATE",(slug,)).fetchone()
    if not r:raise ValueError("Unknown protocol")
    return r
def create(c,r,actor):
    actor=identity(actor)
    slug=text(r.get("slug"),1,120)
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*",slug):raise ValueError("Invalid slug")
    fields=[text(r.get(k),5,240 if k=="title" else 12000) for k in ("title","question","method","endpoints","limitations","funding_disclosure","public_authors","rights_note")]
    row=c.execute("INSERT INTO research_protocols(slug,title,question,method,endpoints,limitations,funding_disclosure,public_authors,rights_note,operator) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id",(slug,*fields,actor)).fetchone()
    event(c,row["id"],actor,"draft-created")
def register(c,slug,reviewer):
    reviewer=identity(reviewer);r=protocol(c,slug)
    if r["state"]!="draft" or r["operator"].strip().lower()==reviewer.lower():raise ValueError("Independent protocol review required")
    c.execute("UPDATE research_protocols SET state='registered',protocol_reviewer=%s,protocol_reviewed_at=now() WHERE id=%s",(reviewer,r["id"]))
    event(c,r["id"],reviewer,"protocol-registered")
def add_sample(c,slug,r,actor):
    p=protocol(c,slug);actor=identity(actor)
    if p["state"]!="registered":raise ValueError("Registered protocol without finalized results required")
    fields=[text(r.get(k),1,2000) for k in ("sample_code","material_reference","batch_reference","condition_note")]
    c.execute("INSERT INTO research_samples(protocol_id,sample_code,material_reference,batch_reference,condition_note,recorded_by) VALUES (%s,%s,%s,%s,%s,%s)",(p["id"],*fields,actor))
    event(c,p["id"],actor,"sample-recorded")
def observe(c,slug,r,actor):
    p=protocol(c,slug);actor=identity(actor)
    if p["state"]!="registered":raise ValueError("Registered protocol without finalized results required")
    sample=c.execute("SELECT id FROM research_samples WHERE protocol_id=%s AND sample_code=%s",(p["id"],text(r.get("sample_code"),1,2000))).fetchone()
    if not sample:raise ValueError("Sample must belong to protocol")
    at=datetime.fromisoformat(text(r.get("observed_at"),1,100).replace("Z","+00:00"))
    if at.tzinfo is None or at<p["protocol_reviewed_at"]:raise ValueError("Timestamp with timezone after registration required")
    from datetime import timezone
    if at>datetime.now(timezone.utc):raise ValueError("Observation cannot be in the future")
    vals=[text(r.get(k),1,4000) for k in ("endpoint","observed_value","unit","method_note","evidence_reference")]
    c.execute("INSERT INTO research_observations(sample_id,endpoint,observed_value,unit,method_note,evidence_reference,recorded_by,observed_at) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",(sample["id"],*vals,actor,at))
    event(c,p["id"],actor,"observation-recorded")
def publish_results(c,slug,r,reviewer):
    p=protocol(c,slug);reviewer=identity(reviewer)
    if p["state"]!="registered" or p["operator"].strip().lower()==reviewer.lower():raise ValueError("Independent results review required")
    actors=c.execute("SELECT recorded_by FROM research_samples WHERE protocol_id=%s UNION SELECT o.recorded_by FROM research_observations o JOIN research_samples s ON s.id=o.sample_id WHERE s.protocol_id=%s",(p["id"],p["id"])).fetchall()
    if reviewer.lower() in {a["recorded_by"].strip().lower() for a in actors}:raise ValueError("Reviewer cannot be sample or observation recorder")
    if not c.execute("SELECT 1 FROM research_observations o JOIN research_samples s ON s.id=o.sample_id WHERE s.protocol_id=%s LIMIT 1",(p["id"],)).fetchone():raise ValueError("Actual documented observations required")
    if r.get("publication_rights_confirmed") is not True or r.get("privacy_reviewed") is not True:raise ValueError("Publication rights and privacy review required")
    summary=text(r.get("summary"),10);limits=text(r.get("limitations"),10);evidence=text(r.get("evidence_reference"),5,1000)
    c.execute("UPDATE research_protocols SET state='results-reviewed',result_summary=%s,result_limitations=%s,result_evidence_reference=%s,result_reviewer=%s,result_reviewed_at=now() WHERE id=%s",(summary,limits,evidence,reviewer,p["id"]))
    event(c,p["id"],reviewer,"results-reviewed")
def withdraw(c,slug,actor):
    p=protocol(c,slug);actor=identity(actor)
    if p["state"]=="withdrawn":raise ValueError("Already withdrawn")
    c.execute("UPDATE research_protocols SET state='withdrawn' WHERE id=%s",(p["id"],))
    event(c,p["id"],actor,"withdrawn")
def search(q="",page=1,slug=None):
    with db() as c:
        if slug is not None:
            row=c.execute("SELECT * FROM public_research_protocols WHERE slug=%s",(slug,)).fetchone()
            return dict(row,url=SITE+"/studies/"+row["slug"]) if row else None
        q=q[:150].strip()
        rows=c.execute("SELECT * FROM public_research_protocols WHERE (%s='' OR to_tsvector('simple',title||' '||question||' '||method) @@ plainto_tsquery('simple',%s)) ORDER BY protocol_reviewed_at DESC,slug LIMIT 25 OFFSET %s",(q,q,(page-1)*24)).fetchall()
    return {"studies":[dict(r,url=SITE+"/studies/"+r["slug"]) for r in rows[:24]],"page":page,"has_more":len(rows)>24,"scope":"Registered protocols are not results; reviewed summaries are not automatically peer-reviewed publications."}
def get(h,p,a):
    if p not in ("/studies","/api/v1/studies") and not p.startswith(("/studies/","/api/v1/studies/")):return False
    api=p.startswith("/api/");root="/api/v1/studies" if api else "/studies"
    if p==root:
        q=a.get("q",[""])[0][:150]
        try:page=max(1,min(500,int(a.get("page",["1"])[0])))
        except ValueError:page=1
        r=search(q,page)
        if api:h.reply(200,json_safe(r),"application/json");return True
        body='<h1>Research study registry</h1><p>Registered research protocols and independently reviewed summaries. Registration is not proof of scientific results or peer review.</p><form method="get"><label>Search studies<input name="q" value="'+e(q)+'"></label><button>Search</button></form><div class="grid">'+''.join('<article class="tile"><h2><a href="/studies/'+e(s["slug"])+'">'+e(s["title"])+'</a></h2><p>'+e(s["question"])+'</p><p>'+e(s["state"])+'</p></article>' for s in r["studies"])+'</div>'
        if not r["studies"]:body+='<p>No public registered studies match. No findings can be inferred from this.</p>'
        if page>1:body+='<a href="?'+e(urlencode(dict(q=q,page=page-1)))+'">Previous</a> '
        if r["has_more"]:body+='<a href="?'+e(urlencode(dict(q=q,page=page+1)))+'">Next</a>'
        h.reply(200,shell("Research study registry","Registered research protocols and reviewed results","/studies",body,not r["studies"] or bool(q) or page>1,crumbs=[("Home","/"),("Research studies","/studies")]));return True
    slug=p[len(root)+1:];r=search(slug=slug)
    if not r:h.reply(404,"Study not found","text/plain");return True
    if api:h.reply(200,json_safe(r),"application/json");return True
    body='<article class="reference-body"><span class="eyebrow">'+e(r["state"])+'</span><h1>'+e(r["title"])+'</h1><p>'+e(r["public_authors"])+'</p><p>Registered '+e(r["protocol_reviewed_at"])+'</p>'
    for key,label in (("question","Research question"),("method","Method"),("endpoints","Endpoints"),("limitations","Protocol limitations"),("funding_disclosure","Funding and conflicts")):
        body+='<h2>'+label+'</h2><p>'+e(r[key])+'</p>'
    if r["result_summary"]:body+='<h2>Reviewed results summary</h2><p>'+e(r["result_summary"])+'</p><h2>Results limitations</h2><p>'+e(r["result_limitations"])+'</p><p>Reviewed '+e(r["result_reviewed_at"])+'</p>'
    else:body+='<aside>Protocol only. No reviewed results published.</aside>'
    body+='</article>'
    h.reply(200,shell(r["title"],r["question"],p,body,crumbs=[("Home","/"),("Studies","/studies"),(r["title"],p)]));return True
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=["create","register","sample","observe","publish-results","withdraw"])
    parser.add_argument("--slug");parser.add_argument("--actor",required=True);parser.add_argument("--file")
    a=parser.parse_args()
    if a.action in ("create","sample","observe","publish-results") and not a.file:parser.error("--file required")
    if a.action!="create" and not a.slug:parser.error("--slug required")
    data=json.loads(Path(a.file).read_text()) if a.file else {}
    with db() as c:
        if a.action=="create":create(c,data,a.actor)
        elif a.action=="register":register(c,a.slug,a.actor)
        elif a.action=="sample":add_sample(c,a.slug,data,a.actor)
        elif a.action=="observe":observe(c,a.slug,data,a.actor)
        elif a.action=="publish-results":publish_results(c,a.slug,data,a.actor)
        else:withdraw(c,a.slug,a.actor)
    print("Recorded. No raw evidence exported.")
if __name__=="__main__":main()

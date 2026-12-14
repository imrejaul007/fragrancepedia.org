"""Controlled review and comparative assessment workflow.
Only named operators with genuine evidence may use these commands.
The environment gate is not proof of independent governance.
"""
import os,json,math,argparse
from pathlib import Path
from server import db
WEIGHTS={"product_quality":20,"safety_documentation":15,"customer_reputation":15,"origin_transparency":10,"application_performance":10,"pricing_transparency":10,"range_availability":5,"delivery":5,"batch_consistency":5,"support_reliability":5}
VERSION="proposed-v1"
def enabled():return os.getenv("FP_GOVERNANCE_ENABLED")=="1"
def score(criteria,evidence):
    if not isinstance(criteria,dict) or not isinstance(evidence,dict) or set(criteria)!=set(WEIGHTS) or set(evidence)!=set(WEIGHTS):raise ValueError("Every criterion requires a score and evidence")
    for key,val in criteria.items():
        if isinstance(val,bool) or not isinstance(val,(int,float)) or not math.isfinite(val) or not 0<=val<=100:raise ValueError("Criterion scores must be 0–100")
        refs=evidence[key]
        if not isinstance(refs,list) or not refs or not all(isinstance(x,str) and x.startswith("https://") for x in refs):raise ValueError("Public source links required per criterion")
    return round(sum(criteria[k]*w/100 for k,w in WEIGHTS.items()),2)
def require_governance():
    if not enabled():raise ValueError("Independent governance launch gate is closed")
def names(a,b,disclosure):
    if not a.strip() or not b.strip() or a.casefold().strip()==b.casefold().strip() or not disclosure.strip():raise ValueError("Two distinct named reviewers and conflict disclosure required")
def publish_experience(r):
    require_governance();names(r["moderator"],r["second_reviewer"],r["conflict_disclosure"])
    if r.get("consent") is not True or r.get("verification") not in ("customer-confirmed","purchase-evidence-reviewed") or not r.get("private_evidence_reference","").strip() or not r.get("experience","").strip() or not r.get("public_alias","").strip():raise ValueError("Consent and real transaction or customer evidence required")
    with db() as c:
        s=c.execute("SELECT id FROM records WHERE slug=%s AND status='published' AND kind IN ('suppliers','manufacturers')",(r["supplier_slug"],)).fetchone()
        i=c.execute("SELECT id FROM inbox WHERE id=%s AND type='review' AND consent AND status IN ('reviewing','closed')",(r["inbox_id"],)).fetchone()
        if not s or not i:raise ValueError("Published supplier and actual review submission required")
        c.execute("""INSERT INTO customer_experiences(supplier_id,inbox_id,public_alias,application,experience,rating,verification,private_evidence_reference,consent,conflict_disclosure,moderator,second_reviewer) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,true,%s,%s,%s)""",(s["id"],i["id"],r["public_alias"],r["application"],r["experience"],r["rating"],r["verification"],r["private_evidence_reference"],r["conflict_disclosure"],r["moderator"],r["second_reviewer"]))
def publish_assessment(r):
    require_governance();names(r["evaluator"],r["second_reviewer"],r["conflict_disclosure"]);score(r["criteria"],r["evidence"])
    if not r["comparison_group"].strip():raise ValueError("Comparison group required")
    with db() as c:
        s=c.execute("SELECT id FROM records WHERE slug=%s AND status='published' AND kind IN ('suppliers','manufacturers')",(r["supplier_slug"],)).fetchone()
        if not s:raise ValueError("Published supplier required")
        c.execute("""INSERT INTO supplier_assessments(supplier_id,comparison_group,methodology_version,criteria,evidence,conflict_disclosure,evaluator,second_reviewer) VALUES (%s,%s,%s,%s::jsonb,%s::jsonb,%s,%s,%s)""",(s["id"],r["comparison_group"],VERSION,json.dumps(r["criteria"]),json.dumps(r["evidence"]),r["conflict_disclosure"],r["evaluator"],r["second_reviewer"]))
def reviews(slug):
    if not enabled():return []
    with db() as c:return c.execute("""SELECT x.public_alias,x.application,x.experience,x.rating,x.verification,x.conflict_disclosure,x.reviewed_at FROM customer_experiences x JOIN records r ON r.id=x.supplier_id WHERE r.slug=%s AND r.status='published' AND x.withdrawn_at IS NULL AND x.consent ORDER BY x.reviewed_at DESC LIMIT 100""",(slug,)).fetchall()
def rankings(group):
    if not enabled() or not group:return []
    with db() as c:rows=c.execute("""SELECT r.title,r.slug,r.kind,a.criteria,a.evidence,a.conflict_disclosure,a.reviewed_at,a.methodology_version FROM supplier_assessments a JOIN records r ON r.id=a.supplier_id WHERE a.comparison_group=%s AND a.methodology_version=%s AND a.withdrawn_at IS NULL AND r.status='published' ORDER BY r.title LIMIT 1000""",(group,VERSION)).fetchall()
    if len(rows)<3:return []
    for r in rows:r["score"]=score(r["criteria"],r["evidence"])
    return sorted(rows,key=lambda r:(-r["score"],r["title"]))
def withdraw(kind,id):
    require_governance()
    table={"review":"customer_experiences","assessment":"supplier_assessments"}[kind]
    with db() as c:c.execute("UPDATE "+table+" SET withdrawn_at=now() WHERE id=%s AND withdrawn_at IS NULL",(id,))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("action",choices=["review","assessment","withdraw-review","withdraw-assessment"]);p.add_argument("value");a=p.parse_args()
    if a.action.startswith("withdraw-"):withdraw(a.action.split("-")[1],int(a.value))
    else:
        r=json.loads(Path(a.value).read_text())
        (publish_experience if a.action=="review" else publish_assessment)(r)

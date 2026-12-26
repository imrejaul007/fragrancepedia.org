"""Controlled English editorial intake and review correspondence.

Receipt structure/digest do not authenticate a reviewer. Only an authorized
operator may attest that original private evidence was verified. No automatic
approval, source claim, or public identity inference.
"""
from datetime import date
import hashlib, json, re

SAFE_KINDS={"encyclopedia","chemicals","ingredients","documentation",
            "market-intelligence","regulations","applications","testing","research"}

def canonical_payload(rows):
    from record_ops import validated_batch
    clean=validated_batch(rows)
    if any(r["kind"] not in SAFE_KINDS or not r["body"] for r in clean):
        raise ValueError("Record outside editorial scope or missing body")
    return sorted(clean,key=lambda r:(r["kind"],r["slug"]))

def payload_digest(rows):
    return hashlib.sha256(json.dumps(canonical_payload(rows),ensure_ascii=False,
                          sort_keys=True,separators=(",",":")).encode()).hexdigest()

def receipt_issues(row,receipt,*,today=None):
    if not isinstance(receipt,dict):return ["No controlled review receipt"]
    issues=[]
    today=today or date.today()
    if receipt.get("site")!="fragrancepedia.org" or receipt.get("locale")!="en":
        issues.append("Wrong site or locale")
    if receipt.get("slug")!=row.get("slug") or receipt.get("kind")!=row.get("kind"):
        issues.append("Wrong record identity")
    if receipt.get("status")!="reviewed" or receipt.get("confirmed_qualified_review") is not True:
        issues.append("Qualified review not confirmed")
    if receipt.get("payload_sha256")!=payload_digest([row]):
        issues.append("Content differs")
    for key in ("named_editor","private_evidence_reference","review_scope"):
        v=receipt.get(key)
        if not isinstance(v,str) or not v.strip() or len(v)>500 or any(ord(c)<32 for c in v):
            issues.append("Missing or invalid "+key)
    proof=receipt.get("private_evidence_sha256")
    if not isinstance(proof,str) or not re.fullmatch("[0-9a-f]{64}",proof) or len(set(proof))==1:
        issues.append("Invalid evidence digest")
    try:
        dt=date.fromisoformat(receipt["reviewed_on"])
        if dt.isoformat()!=receipt["reviewed_on"] or dt>today:issues.append("Invalid review date")
    except (KeyError,ValueError,TypeError):issues.append("Invalid review date")
    if receipt.get("rights_confirmed") is not True or receipt.get("affiliation_disclosure_checked") is not True:
        issues.append("Rights/disclosure not confirmed")
    return issues

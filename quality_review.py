"""Non-destructive quality checks; warnings are not independent verification."""
import argparse,json,re,unicodedata
from collections import Counter,defaultdict
from urllib.parse import urlsplit
ORG_KINDS={"suppliers","manufacturers","buyers","brands","laboratories"}
def normalized(value):
    return "".join(c for c in unicodedata.normalize("NFKC",str(value)).casefold() if c.isalnum())
def domain(value):
    try:
        u=urlsplit(str(value))
        if u.scheme not in ("http","https") or u.username or u.password:return ""
        host=(u.hostname or "").lower().removeprefix("www.").rstrip(".")
        # Reject malformed authority, whitespace, bad ports and non-domain placeholders.
        _=u.port
        ascii_host=host.encode("idna").decode("ascii")
        if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)+",ascii_host):return ""
        return ascii_host
    except (ValueError,UnicodeError):return ""
def inspect(rows):
    findings=[];groups=defaultdict(list);titles=defaultdict(list)
    for r in rows:
        data=r.get("public_data");kind=r["kind"];flags=[]
        if not isinstance(data,dict):
            flags.append("invalid_public_data")
            data={}
        if len(str(r.get("summary") or "").strip())<50:flags.append("summary_needs_detail")
        if len(str(r.get("body") or "").strip())<160:flags.append("body_needs_detail")
        if not domain(r.get("source_url","")):flags.append("invalid_source_url")
        if kind in ORG_KINDS:
            if not data.get("legal_name"):flags.append("legal_identity_missing")
            if not domain(data.get("website","")):flags.append("official_website_missing_or_invalid")
            if not data.get("affiliation"):flags.append("affiliation_disclosure_missing")
            if kind=="manufacturers" and not data.get("manufacturing_country"):flags.append("manufacturing_origin_unconfirmed")
            d=domain(data.get("website",""))
            if d:groups[d].append(r["slug"])
            n=normalized(data.get("legal_name") or r["title"])
            if n:titles[n].append(r["slug"])
        if kind=="fragrances":
            for k in ("mixture_identifier","applications","concentration_basis","manufacturer_reference"):
                if not data.get(k):flags.append("missing_"+k)
        if kind=="regulations" and not data.get("limitations"):flags.append("regulatory_scope_missing")
        if kind=="research":
            for k in ("methodology","limitations","authors"):
                if not data.get(k):flags.append("missing_"+k)
        if flags:findings.append({"slug":r["slug"],"kind":kind,"flags":flags})
    duplicates=[{"reason":reason,"key":key,"slugs":sorted(v)} for reason,group in (("shared_website_domain",groups),("similar_legal_name",titles)) for key,v in group.items() if len(v)>1]
    return {"records_reviewed":len(rows),"flagged_records":len(findings),"findings":findings,"possible_duplicates":duplicates,"flag_counts":dict(Counter(f for x in findings for f in x["flags"])),"notice":"Manual editorial review required. Shared domains may represent legitimate affiliated companies. No records changed."}
def main():
    from server import db
    p=argparse.ArgumentParser();p.add_argument("--status",choices=["draft","published"],default="draft");p.add_argument("--limit",type=int,default=1000);p.add_argument("--after",type=int,default=0);a=p.parse_args()
    if not 1<=a.limit<=10000 or a.after<0:p.error("Invalid bounds")
    with db() as c:rows=c.execute("SELECT id,slug,kind,title,summary,body,source_url,public_data FROM records WHERE status=%s AND id>%s ORDER BY id LIMIT %s",(a.status,a.after,a.limit)).fetchall()
    report=inspect(rows);report["next_after"]=rows[-1]["id"] if rows else None;print(json.dumps(report,ensure_ascii=False))
if __name__=="__main__":main()

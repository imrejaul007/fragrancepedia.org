from contextlib import nullcontext
import csv,io,json,re
from urllib.parse import urlsplit
from content import SECTIONS
from quality_review import domain

def db():
    # Intake validation is also used without a database connection.
    from server import db as connect
    return connect()
FIELDS=("legal_name","website","headquarters","manufacturing_country","fulfilment_country","business_type","applications","export_markets","minimum_order","samples","document_types","affiliation","cas","formula","synonyms","methodology","limitations","authors","license","fragrance_family","notes","mixture_identifier","carrier","concentration_basis","manufacturer_reference","batch_traceability","test_method","accreditation_scope","packaging_material","equipment_type")
def clean_record(r):
    if not isinstance(r,dict):raise ValueError("Object required")
    out={k:str(r.get(k) or "").strip() for k in ("slug","kind","title","summary","body","country_code","source_url","source_title")}
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*",out["slug"]) or len(out["slug"])>160:raise ValueError("Invalid slug")
    if out["kind"] not in SECTIONS:raise ValueError("Unknown department")
    if not out["title"] or len(out["title"])>240 or not out["summary"] or len(out["summary"])>2000 or len(out["body"])>60000:raise ValueError("Invalid title, summary or body")
    if out["country_code"] and not re.fullmatch("[A-Z]{2}",out["country_code"]):raise ValueError("Country must be ISO alpha-2")
    raw_url=r.get("source_url")
    if not isinstance(raw_url,str) or any(ord(ch)<33 or ord(ch)==127 for ch in raw_url):
        raise ValueError("Public HTTPS source and title required")
    try:
        u=urlsplit(out["source_url"])
        if u.scheme!="https" or not domain(out["source_url"]) or u.username or u.password or not out["source_title"]:raise ValueError("Public HTTPS source and title required")
    except (ValueError,UnicodeError):
        raise ValueError("Public HTTPS source and title required") from None
    pd=r.get("public_data")
    if pd is None or pd=="":pd={}
    if isinstance(pd,str):pd=json.loads(pd)
    if not isinstance(pd,dict):raise ValueError("Public data must be an object")
    out["public_data"]={k:str(v)[:1000] for k,v in pd.items() if k in FIELDS and v is not None}
    return out
def parse_import(raw,fmt):
    if fmt=="json":rows=json.loads(raw.decode("utf-8-sig"))
    elif fmt=="csv":rows=list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    elif fmt=="xlsx":
        from openpyxl import load_workbook
        import zipfile
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            if sum(i.file_size for i in z.infolist())>25_000_000:raise ValueError("Workbook expands beyond limit")
        w=load_workbook(io.BytesIO(raw),read_only=True,data_only=True)
        try:
            it=w.active.iter_rows(values_only=True);headers=next(it);rows=[]
            for vals in it:
                if len(rows)>=1000:raise ValueError("Maximum 1000 rows")
                if any(v is not None for v in vals):rows.append(dict(zip(headers,vals)))
        finally:w.close()
    else:raise ValueError("Choose JSON, CSV or XLSX")
    if not isinstance(rows,list) or not 1<=len(rows)<=1000:raise ValueError("Expected 1–1000 rows")
    return validated_batch(rows)
def validated_batch(rows):
    if not isinstance(rows,list) or not 1<=len(rows)<=1000:raise ValueError("Expected 1–1000 rows")
    clean=[clean_record(r) for r in rows]
    if len({row["slug"] for row in clean})!=len(clean):raise ValueError("Duplicate record slug in import")
    return clean
def audit(c,r,actor,action):
    c.execute("INSERT INTO revisions(record_id,actor,action,snapshot) VALUES (%s,%s,%s,%s::jsonb)",(r["id"],actor,action,json.dumps(r["snapshot"],default=str)))
def save_rows(rows,actor,*,editorial=False):
    if editorial:
        from editorial_gate import canonical_payload
        rows=canonical_payload(rows)
    else:
        rows=validated_batch(rows)
    with db() as c:
        for r in rows:
            x=c.execute("""INSERT INTO records(slug,kind,title,summary,body,country_code,source_url,source_title,public_data,editorial_review_required) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s) RETURNING id,to_jsonb(records) AS snapshot""",(r["slug"],r["kind"],r["title"],r["summary"],r["body"],r["country_code"] or None,r["source_url"],r["source_title"],json.dumps(r["public_data"]),editorial)).fetchone()
            audit(c,x,actor,"editorial-import" if editorial else "import")
def edit_draft(r,actor,*,connection=None):
    r=clean_record(r)
    with (nullcontext(connection) if connection is not None else db()) as c:
        x=c.execute("""UPDATE records SET kind=%s,title=%s,summary=%s,body=%s,country_code=%s,source_url=%s,source_title=%s,public_data=%s::jsonb,updated_at=now() WHERE slug=%s AND status='draft' RETURNING id,to_jsonb(records) AS snapshot""",(r["kind"],r["title"],r["summary"],r["body"],r["country_code"] or None,r["source_url"],r["source_title"],json.dumps(r["public_data"]),r["slug"])).fetchone()
        if not x:raise ValueError("Draft not found")
        audit(c,x,actor,"edit")
def consent_receipt(confirmed, proof, signed):
    from datetime import date
    if confirmed is not True or not re.fullmatch("[0-9a-f]{64}",proof or "") or len(set(proof))==1:
        raise ValueError("Documented buyer consent required with private evidence digest")
    try:
        when=date.fromisoformat(signed)
    except (ValueError,TypeError):
        raise ValueError("Buyer consent date required") from None
    if when.isoformat()!=signed or when>date.today():
        raise ValueError("Invalid buyer consent date")
    return {"sha256":proof,"authorized_on":signed}


def transition(slug,actor,action,consent=False,*,connection=None,proof=None,signed=None,editorial_receipt=None,operator_attested=False):
    receipt=None
    with (nullcontext(connection) if connection is not None else db()) as c:
        old=c.execute("SELECT slug,kind,status,title,summary,body,country_code,source_url,source_title,public_data,editorial_review_required FROM records WHERE slug=%s FOR UPDATE",(slug,)).fetchone()
        if not old:raise ValueError("Record not found")
        if action=="publish":
            if old["status"]!="draft":raise ValueError("Only drafts can be published")
            if old["editorial_review_required"]:
                from editorial_gate import receipt_issues
                if operator_attested is not True:
                    raise ValueError("Controlled receipt requires independent operator verification")
                issues=receipt_issues(old,editorial_receipt)
                if issues:raise ValueError("Editorial receipt rejected: "+ "; ".join(issues))
                linked=c.execute("""SELECT EXISTS (
                    SELECT 1 FROM records r WHERE r.slug=%s AND (
                    EXISTS (SELECT 1 FROM documents WHERE record_id=r.id) OR
                    EXISTS (SELECT 1 FROM record_sources WHERE record_id=r.id) OR
                    EXISTS (SELECT 1 FROM record_relations WHERE source_id=r.id OR target_id=r.id) OR
                    EXISTS (SELECT 1 FROM translations WHERE record_id=r.id))) AS present""",
                    (slug,)).fetchone()
                if linked["present"]:raise ValueError("Linked content requires separate controlled review")
            elif editorial_receipt is not None or operator_attested:
                raise ValueError("Controlled receipt only for editorial drafts")
            if old["kind"] in ("rankings","reviews"):raise ValueError("Independent review and ranking governance not yet enabled")
            if old["kind"]=="buyers":
                receipt=consent_receipt(consent,proof,signed)
            else:
                consent=False
            reviewer=editorial_receipt["named_editor"].strip() if old["editorial_review_required"] else actor
            reviewed_on=editorial_receipt["reviewed_on"] if old["editorial_review_required"] else None
            x=c.execute("""UPDATE records SET status='published',reviewer=%s,reviewed_at=COALESCE(%s::date::timestamptz, now()),evidence_status='source-reviewed',public_consent=%s,first_published_at=COALESCE(first_published_at,now()),updated_at=now() WHERE slug=%s RETURNING id,to_jsonb(records) AS snapshot""",(reviewer,reviewed_on,consent,slug)).fetchone()
        elif action in ("withdraw","reopen"):
            target="withdrawn" if action=="withdraw" else "draft"
            if action=="withdraw" and old["status"]!="published":raise ValueError("Only published records can be withdrawn")
            if action=="reopen" and old["status"]!="withdrawn":raise ValueError("Withdraw before reopening")
            x=c.execute("""UPDATE records SET status=%s,public_consent=false,updated_at=now() WHERE slug=%s RETURNING id,to_jsonb(records) AS snapshot""",(target,slug)).fetchone()
        else:raise ValueError("Invalid action")
        if receipt:
            x["snapshot"]["buyer_consent_receipt"]=receipt
        if action=="publish" and old["editorial_review_required"]:
            x["snapshot"]["editorial_receipt_digest"]=editorial_receipt["payload_sha256"]
            x["snapshot"]["editorial_evidence_digest"]=editorial_receipt["private_evidence_sha256"]
        audit(c,x,actor,action)

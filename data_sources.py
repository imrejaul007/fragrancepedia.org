"""Operator-only ingestion. Network fetches use fixed official origins; no web request endpoint.
Raw snapshots are private; publication requires human review and reuse permission.
"""
import argparse,json,hashlib,re,time
from decimal import Decimal
from urllib.parse import urlencode
from urllib.request import Request,urlopen
from server import db,e,shell,json_safe
def fetch_json(url):
    if not url.startswith(("https://pubchem.ncbi.nlm.nih.gov/rest/pug/","https://comtradeapi.un.org/public/v1/preview/")):raise ValueError("Unsupported endpoint")
    req=Request(url,headers={"User-Agent":"Fragrancepedia research ingestion/1.0","Accept":"application/json"})
    with urlopen(req,timeout=30) as r:
        if not r.geturl().startswith(("https://pubchem.ncbi.nlm.nih.gov/rest/pug/","https://comtradeapi.un.org/public/v1/preview/")):raise ValueError("Unexpected redirect")
        raw=r.read(5_000_001)
    if len(raw)>5_000_000:raise ValueError("Snapshot too large")
    return json.loads(raw)
def snapshot(provider,url,payload,actor,terms):
    if not actor.strip() or not terms.strip():raise ValueError("Named operator and source terms required")
    raw=json.dumps(payload,sort_keys=True,ensure_ascii=False,separators=(",",":"))
    digest=hashlib.sha256(raw.encode()).hexdigest()
    with db() as c:
        r=c.execute("INSERT INTO data_import_batches(provider,source_url,payload,payload_sha256,operator,terms_note) VALUES (%s,%s,%s::jsonb,%s,%s,%s) ON CONFLICT(provider,payload_sha256) DO NOTHING RETURNING id",(provider,url,raw,digest,actor,terms)).fetchone()
        if r:return r["id"]
        return c.execute("SELECT id FROM data_import_batches WHERE provider=%s AND payload_sha256=%s",(provider,digest)).fetchone()["id"]
def pubchem(cid,actor,terms):
    if not 0<cid<10**10:raise ValueError("CID required")
    url=f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/{cid}/property/MolecularFormula,MolecularWeight,IUPACName/JSON"
    data=fetch_json(url)
    props=data["PropertyTable"]["Properties"]
    if len(props)!=1 or props[0]["CID"]!=cid:raise ValueError("CID mismatch")
    batch=snapshot("pubchem",url,data,actor,terms)
    from record_ops import clean_record,save_rows
    r=props[0]
    draft=clean_record(dict(slug=f"pubchem-cid-{cid}",kind="chemicals",title=r.get("IUPACName",f"PubChem CID {cid}"),summary=f"Draft chemical reference for PubChem CID {cid}.",body=f"Formula: {r.get('MolecularFormula','not available')}. Molecular weight (g/mol): {r.get('MolecularWeight','not available')}. Source snapshot {batch}. Identity and data rights must be reviewed. This is not a fragrance mixture composition or safety assessment.",source_url=f"https://pubchem.ncbi.nlm.nih.gov/compound/{cid}",source_title="PubChem compound record",public_data={"formula":r.get("MolecularFormula",""),"license":terms}))
    save_rows([draft],actor)
    return batch
def comtrade(reporter,year,flow,classification,actor,terms):
    if not 1<=reporter<=999 or not 1990<=year<=2100 or flow not in ("M","X") or classification not in ("HS","H6","H5","H4","H3","H2","H1","H0"):raise ValueError("Invalid trade dimensions")
    url="https://comtradeapi.un.org/public/v1/preview/C/A/"+classification+"?"+urlencode(dict(reporterCode=reporter,period=year,partnerCode=0,cmdCode="330290",flowCode=flow))
    data=fetch_json(url)
    if not isinstance(data.get("data"),list):raise ValueError("Missing trade rows")
    return snapshot("un-comtrade",url,data,actor,terms)
def reviewed_rows(payload):
    out=[]
    for r in payload.get("data",[]):
        if str(r.get("cmdCode"))!="330290" or r.get("partnerCode")!=0 or r.get("flowCode") not in ("M","X") or r.get("freqCode")!="A" or r.get("customsCode","C00")!="C00" or r.get("motCode",0)!=0 or r.get("partner2Code",0)!=0:continue
        iso=str(r.get("reporterISO",""));cl=str(r.get("classificationCode",""));val=r.get("primaryValue")
        if not re.fullmatch("[A-Z]{3}",iso) or not re.fullmatch("[A-Z0-9]{1,12}",cl) or val is None:continue
        v=Decimal(str(val))
        if not v.is_finite() or v<0:continue
        weight=r.get("netWgt")
        w=Decimal(str(weight)) if weight is not None else None
        if w is not None and (not w.is_finite() or w<0):w=None
        out.append((int(r["reporterCode"]),iso,int(r["refYear"]),cl,"330290",r["flowCode"],v,w,r.get("isReported"),r.get("isAggregate")))
    keys=[(x[0],x[2],x[3],x[5]) for x in out]
    if len(keys)!=len(set(keys)):raise ValueError("Ambiguous duplicate trade dimensions; review raw dataset")
    return out
def approve(batch,reviewer,methodology,rights):
    if not all(x.strip() for x in (reviewer,methodology,rights)):raise ValueError("Named review, methodology and reuse rights required")
    with db() as c:
        r=c.execute("SELECT payload,operator,source_url FROM data_import_batches WHERE id=%s AND provider='un-comtrade'",(batch,)).fetchone()
        if not r or r["operator"].strip().casefold()==reviewer.strip().casefold():raise ValueError("Separate reviewer required")
        if "scope" in r["payload"]:
            from trade_pilot import inspect_snapshot
            eligible, _ = inspect_snapshot(r["source_url"], r["payload"])
            rows = reviewed_rows({"data": eligible})
        else:
            rows=reviewed_rows(r["payload"])
        if not rows:raise ValueError("No eligible records")
        for x in rows:c.execute("""INSERT INTO trade_indicators(batch_id,reporter_code,reporter_iso,year,classification,commodity_code,flow,value_usd,net_weight_kg,is_reported,is_aggregate,reviewer,methodology,rights_note) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",(batch,*x,reviewer,methodology,rights))
def public_trade():
    with db() as c:return c.execute("""SELECT DISTINCT ON (reporter_code,year,classification,flow) * FROM public_trade_indicators ORDER BY reporter_code,year,classification,flow,reviewed_at DESC,id DESC LIMIT 500""").fetchall()
def get(h,p,a):
    if p not in ("/trade-statistics","/api/v1/trade-statistics"):return False
    rows=public_trade()
    note="HS 330290 is a broad non-food industrial odoriferous-mixture category, not the total fragrance oil market. No extrapolation, mirror totals or missing-value substitution. Coverage limited to reviewed snapshots."
    if p.startswith("/api/"):h.reply(200,json_safe({"data":rows,"limitations":note}),"application/json");return True
    body='<h1>International trade statistics</h1><p>'+e(note)+'</p>'+(''.join('<article class="tile"><h2>'+e(r["reporter_iso"])+' · '+e(r["year"])+'</h2><p>'+e(r["classification"])+' · '+e(r["flow"])+' · USD '+e(r["value_usd"])+'</p><p>'+e(r["methodology"])+'</p><a href="'+e(r["source_url"])+'">Source query</a> · '+e(r["reviewed_at"])+'</article>' for r in rows) or '<p>No reviewed trade data has been published.</p>')
    h.reply(200,shell("International trade statistics",note,p,body,not rows));return True
if __name__=="__main__":
    p=argparse.ArgumentParser();s=p.add_subparsers(dest="cmd",required=True)
    x=s.add_parser("pubchem");x.add_argument("cid",type=int)
    x=s.add_parser("comtrade");x.add_argument("reporter",type=int);x.add_argument("year",type=int);x.add_argument("flow",choices=["M","X"]);x.add_argument("--classification",default="HS")
    for x in (s.choices["pubchem"],s.choices["comtrade"]):x.add_argument("--actor",required=True);x.add_argument("--terms",required=True)
    x=s.add_parser("approve-trade");x.add_argument("batch",type=int);x.add_argument("--reviewer",required=True);x.add_argument("--methodology",required=True);x.add_argument("--rights",required=True)
    x=s.add_parser("withdraw-trade");x.add_argument("id",type=int)
    a=p.parse_args()
    if a.cmd=="pubchem":print("Private snapshot:",pubchem(a.cid,a.actor,a.terms))
    elif a.cmd=="comtrade":print("Private snapshot:",comtrade(a.reporter,a.year,a.flow,a.classification,a.actor,a.terms))
    elif a.cmd=="approve-trade":approve(a.batch,a.reviewer,a.methodology,a.rights)
    else:
        with db() as c:c.execute("UPDATE trade_indicators SET withdrawn_at=now() WHERE id=%s",(a.id,))

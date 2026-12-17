"""Public reference tools and gated editorial workflows."""
import os,json,base64,hmac,hashlib,re,math
from urllib.parse import parse_qs,quote,urlsplit
from datetime import date
from server import db,e,shell,listing,details,cards,SITE,json_safe
from content import SECTIONS,SOURCES
from record_ops import parse_import,save_rows,edit_draft,transition,FIELDS,clean_record
def page(h,title,body,path,noindex=False):
    h.reply(200,shell(title,title+" | Fragrancepedia",path,body,noindex))
    return True
def api(h,obj,status=200):
    h.reply(status,json_safe(obj),"application/json");return True
def one(a,k,default=""):
    return a.get(k,[default])[0]
def countries():
    import pycountry
    return sorted([(x.alpha_2,x.name) for x in pycountry.countries],key=lambda x:x[1])
def actor(h):return h.staff["username"]+" ("+h.staff["display_name"]+")"
def csrf(h):
    from staff import token
    return token(h.staff)
def admin_ok(h):
    from staff import authenticate
    if os.getenv("FP_ADMIN_ENABLED")!="1":h.reply(404,"Not found","text/plain");return False
    account=authenticate(h.headers.get("Authorization",""))
    if account:
        h.staff=account
        return True
    h.send_response(401);h.send_header("WWW-Authenticate",'Basic realm="Fragrancepedia editorial"');h.send_header("Cache-Control","no-store");h.send_header("Content-Length","0");h.end_headers();return False
def enabled():
    return os.getenv("FP_SUBMISSIONS_ENABLED")=="1" and bool(re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",os.getenv("FP_CONTACT_EMAIL","")))
def hidden(h):return '<input type="hidden" name="csrf" value="'+csrf(h)+'">'
def field(name,value="",area=False):
    return '<label>'+e(name.replace("_"," ").title())+(' <textarea name="'+e(name)+'" rows="5">'+e(value)+'</textarea>' if area else ' <input name="'+e(name)+'" value="'+e(value)+'">')+'</label>'
def profile_data(r):
    return '<dl>'+''.join('<dt>'+e(k.replace("_"," ").title())+'</dt><dd>'+e(v)+'</dd>' for k,v in r.items() if k in FIELDS and v)+'</dl>' if r else ""
def profile_extras(id):
    with db() as c:
        x=c.execute("SELECT public_data FROM records WHERE id=%s AND status='published'",(id,)).fetchone()
        refs=c.execute("SELECT title,url,claim,publisher,license,accessed_at FROM record_sources WHERE record_id=%s ORDER BY id",(id,)).fetchall()
        related=c.execute("""SELECT r.kind,r.slug,r.title,t.relation FROM record_relations t JOIN records r ON r.id=t.target_id WHERE t.source_id=%s AND r.status='published' ORDER BY r.title LIMIT 30""",(id,)).fetchall()
        docs=c.execute("""SELECT document_type,issuer,verification,issued_at,expires_at FROM documents WHERE record_id=%s AND verification IN ('issuer-confirmed','independent-reviewed') AND (expires_at IS NULL OR expires_at>=CURRENT_DATE)""",(id,)).fetchall()
    html=profile_data(x["public_data"] if x else {})
    if refs:html+='<h2>Claim-level sources</h2>'+''.join('<p><a href="'+e(r["url"])+'">'+e(r["title"])+'</a> — '+e(r["claim"])+' <small>'+e(r["publisher"] or "")+' · '+e(r["accessed_at"])+'</small></p>' for r in refs)
    if related:html+='<h2>Related records</h2>'+''.join('<p>'+e(r["relation"])+' → <a href="/'+e(r["kind"])+'/'+e(r["slug"])+'">'+e(r["title"])+'</a></p>' for r in related)
    from reputation import reviews
    with db() as c:identity=c.execute("SELECT slug FROM records WHERE id=%s AND status='published'",(id,)).fetchone()
    if identity:
        rr=reviews(identity["slug"])
        if rr:html+='<h2>Moderated customer experiences</h2>'+''.join('<article class="tile"><h3>'+e(x["public_alias"])+' · '+e(x["rating"])+'/5</h3><p>'+e(x["experience"])+'</p><p>'+e(x["verification"])+' · '+e(x["conflict_disclosure"])+'</p></article>' for x in rr)
    if docs:html+='<h2>Reviewed document metadata</h2>'+''.join('<p>'+e(d["document_type"])+' · '+e(d["issuer"])+' · '+e(d["verification"])+'</p>' for d in docs)
    return html
def get_record(kind,slug):
    r=details(kind,slug)
    if not r:return None
    with db() as c:
        r["public_data"]={k:v for k,v in c.execute("SELECT public_data FROM records WHERE id=%s AND status='published'",(r["id"],)).fetchone()["public_data"].items() if k in FIELDS}
        r["sources"]=c.execute("SELECT title,url,claim,publisher,license,accessed_at FROM record_sources WHERE record_id=%s ORDER BY id",(r["id"],)).fetchall()
    return r
def matching(application,country):
    with db() as c:
        return c.execute("""SELECT id,kind,slug,title,summary,country_code,source_url,source_title,evidence_status,public_data->>'applications' AS applications FROM records WHERE status='published' AND kind IN ('suppliers','manufacturers') AND (%s='' OR EXISTS (SELECT 1 FROM regexp_split_to_table(lower(coalesce(public_data->>'applications','')), '\\s*[,;]\\s*') AS apps(value) WHERE trim(value)=lower(%s))) AND (%s='' OR country_code=%s OR EXISTS (SELECT 1 FROM regexp_split_to_table(upper(coalesce(public_data->>'export_markets','')), '\\s*[,;]\\s*') AS markets(value) WHERE trim(value)=%s)) ORDER BY title,id LIMIT 50""",(application,application,country,country,country)).fetchall()
def observations():
    with db() as c:
        return c.execute("""SELECT country_code,application,terms,count(*) AS observations,count(DISTINCT lower(source_organization)) AS sources,jsonb_agg(DISTINCT jsonb_build_object('url',source_url,'title',source_title)) AS sources_cited,round(avg(price_usd_per_kg),2) AS mean_usd_per_kg,min(price_usd_per_kg) AS low,max(price_usd_per_kg) AS high,min(observed_on) AS period_start,max(observed_on) AS period_end FROM market_observations WHERE reviewed_at IS NOT NULL AND public_permission AND observed_on BETWEEN CURRENT_DATE-90 AND CURRENT_DATE GROUP BY country_code,application,terms HAVING count(DISTINCT lower(source_organization))>=3 ORDER BY country_code,application,terms LIMIT 200""").fetchall()
def calculate(mode,mass,pct,price=0):
    if not all(math.isfinite(x) for x in (mass,pct,price)) or not 0<mass<=1e9 or not 0<=pct<=100 or not 0<=price<=1e9:raise ValueError("Enter valid positive mass and percentage between 0 and 100")
    if mode=="finished":fr=mass*pct/100;base=mass-fr
    elif mode=="wax":base=mass;fr=mass*pct/100
    elif mode=="dilution":fr=mass*pct/100;base=mass-fr
    else:raise ValueError("Unknown calculation")
    return {"fragrance_g":round(fr,4),"base_g":round(base,4),"total_g":round(fr+base,4),"fragrance_cost":round(fr/1000*price,4),"warning":"Arithmetic only. Not a formulation safety recommendation or IFRA limit. Check mixture-specific documents, base compatibility and local regulations."}
def admin_page(h,a):
    if not admin_ok(h):return True
    tab=one(a,"tab","records")
    if tab in ("inbox","market") and h.staff["role"]=="editor":h.reply(403,"Reviewer access required","text/plain");return True
    nav='<p class="actions"><a href="/admin">Records</a><a href="/admin?tab=import">Import</a><a href="/admin?tab=inbox">Private inbox</a><a href="/admin?tab=market">Market data</a><a href="/admin?tab=evidence">Evidence</a> <a href="/admin/profile-claims">Profile claims</a></p>'
    body='<h1>Editorial administration</h1>'+nav
    if tab=="import":
        body+='<h2>Bulk import drafts</h2><p>Paste JSON array or CSV. XLSX supported via operator CLI. 1–1,000 rows; duplicate slugs fail the complete transaction.</p><form method="post" action="/admin/import">'+hidden(h)+'<label>Format<select name="format"><option>json</option><option>csv</option></select></label>'+field("data","",True)+'<button>Import drafts</button></form>'
    elif tab=="inbox":
        with db() as c:rows=c.execute("SELECT * FROM inbox ORDER BY created_at DESC LIMIT 100").fetchall()
        for r in rows:
            body+='<article class="tile"><h2>'+e(r["type"])+' · '+e(r["status"])+'</h2><p>'+e(r["name"])+' · '+e(r["email"])+' · '+e(r["country_code"] or "")+'</p><p>'+e(r["message"])+'</p><form method="post" action="/admin/inbox">'+hidden(h)+'<input type="hidden" name="id" value="'+str(r["id"])+'"><select name="status"><option>reviewing</option><option>closed</option></select><button>Update</button></form></article>'
    elif tab=="market":
        body+='<h2>Reviewed market observation</h2><p>Only real source-backed prices with consistent terms and permission; aggregated only with three distinct source organizations.</p><form method="post" action="/admin/market">'+hidden(h)+''.join(field(k) for k in ("country_code","application","price_usd_per_kg","observed_on","source_url","source_title","source_organization","terms"))+'<label><input type="checkbox" name="confirm" value="yes" required> Source, comparability, permission and date reviewed</label><button>Record observation</button></form>'
    elif tab=="evidence":
        body+='<h2>Attach claim source</h2><form method="post" action="/admin/source">'+hidden(h)+''.join(field(k) for k in ("slug","url","title","publisher","license","claim"))+'<label><input type="checkbox" name="confirm" value="yes" required> Source and reuse rights reviewed</label><button>Attach to draft</button></form><h2>Attach relationship</h2><form method="post" action="/admin/relation">'+hidden(h)+''.join(field(k) for k in ("slug","target_slug","relation","evidence_id"))+'<button>Add to draft</button></form><h2>Document verification metadata</h2><form method="post" action="/admin/document">'+hidden(h)+''.join(field(k) for k in ("slug","document_type","issuer","batch_reference","source_url","issued_at","expires_at"))+'<label>Verification<select name="verification"><option>unverified</option><option>issuer-confirmed</option><option>independent-reviewed</option></select></label><label><input type="checkbox" name="confirm" value="yes" required> Actual issuer evidence checked; no document generated</label><button>Save metadata</button></form>'
    elif one(a,"slug"):
        slug=one(a,"slug")
        with db() as c:r=c.execute("SELECT * FROM records WHERE slug=%s",(slug,)).fetchone()
        if not r:return page(h,"Not found",body+"<p>No such record.</p>","/admin",True)
        body+='<h2>'+e(r["title"])+' · '+e(r["status"])+'</h2>'
        if r["status"]=="draft":
            body+='<form method="post" action="/admin/edit">'+hidden(h)+'<input type="hidden" name="slug" value="'+e(slug)+'">'+''.join(field(k,r[k] or "",k in ("summary","body")) for k in ("kind","title","summary","body","country_code","source_url","source_title"))+field("public_data",json.dumps(r["public_data"],ensure_ascii=False),True)+'<button>Save draft</button></form>'
        with db() as c:rev=c.execute("SELECT actor,action,created_at FROM revisions WHERE record_id=%s ORDER BY id DESC LIMIT 30",(r["id"],)).fetchall()
        body+='<h2>Revision history</h2>'+''.join('<p>'+e(x["actor"])+' · '+e(x["action"])+' · '+e(x["created_at"])+'</p>' for x in rev)
    else:
        with db() as c:rows=c.execute("SELECT slug,kind,title,status FROM records ORDER BY id DESC LIMIT 100").fetchall()
        body+='<p>Latest 100 records. Review sources and conflicts before publishing; buyer consent required. Rankings and reviews remain locked until independent governance exists.</p>'
        for r in rows:
            action={"draft":"publish","published":"withdraw","withdrawn":"reopen"}[r["status"]]
            body+='<article class="tile"><h2><a href="/admin?slug='+quote(r["slug"])+'">'+e(r["title"])+'</a></h2><p>'+e(r["kind"])+' · '+e(r["status"])+'</p><form method="post" action="/admin/transition">'+hidden(h)+'<input type="hidden" name="slug" value="'+e(r["slug"])+'"><input type="hidden" name="action" value="'+action+'">'+('<label><input type="checkbox" name="confirm" value="yes" required> Evidence, permissions, privacy and conflicts reviewed</label>'+('<label><input type="checkbox" name="buyer_consent" value="yes" required> Buyer expressly opted in to this version</label><label>Consent date<input type="date" name="consent_date" required></label><label>SHA-256 of private consent evidence<input name="consent_sha256" pattern="[0-9a-f]{64}" required></label>' if r["kind"]=="buyers" else '')+'' if action=="publish" else '')+'<button>'+action.title()+'</button></form></article>'
    return page(h,"Editorial administration",body,"/admin",True)
def get_extra(h,p,a):
    if p=="/admin":return admin_page(h,a)
    if p=="/supplier-evaluations":
        from reputation import rankings,WEIGHTS,VERSION
        group=one(a,"group")[:100];rs=rankings(group)
        body='<h1>Supplier evaluation methodology</h1><p>Proposed version '+e(VERSION)+'. Compare only a defined group with all criteria evidenced. No ranking without independent governance and at least three assessed suppliers.</p>'+profile_data({})+'<dl>'+''.join('<dt>'+e(k.replace("_"," "))+'</dt><dd>'+str(w)+' / 100</dd>' for k,w in WEIGHTS.items())+'</dl><form method="get">'+field("group",group)+'<button>Compare</button></form>'
        body+=''.join('<article class="tile"><h2><a href="/'+e(r["kind"])+'/'+e(r["slug"])+'">'+e(r["title"])+'</a> · '+e(r["score"])+'/100</h2><p>'+e(r["conflict_disclosure"])+'</p><details><summary>Criteria and evidence</summary>'+''.join('<p>'+e(k)+': '+e(v)+' · '+' '.join('<a href="'+e(u)+'">Source</a>' for u in r["evidence"][k])+'</p>' for k,v in r["criteria"].items())+'</details></article>' for r in rs) or '<p>No eligible comparison published.</p>'
        return page(h,"Supplier evaluation methodology",body,p,bool(group))
    if p=="/api/v1/rankings":
        from reputation import rankings
        return api(h,{"group":one(a,"group")[:100],"assessments":rankings(one(a,"group")[:100])})
    if p=="/api/v1/reviews":
        from reputation import reviews
        return api(h,{"reviews":reviews(one(a,"supplier")[:160])})
    if p.startswith("/admin/"):h.reply(404,"Not found","text/plain");return True
    if p=="/submit":
        if not enabled():return page(h,"Contribute","<h1>Contribute to Fragrancepedia</h1><p>Private submissions are currently closed. <a href='/corrections'>Report a public reference error</a>.</p>",p,True)
        body='<h1>Contribute privately</h1><p>Submit a listing request, buyer requirement, research, correction or genuine review. Nothing is automatically published. Contact '+e(os.getenv("FP_CONTACT_EMAIL"))+' for privacy and removal requests.</p><form method="post" action="/submit"><label>Type<select name="type">'+''.join('<option>'+x+'</option>' for x in ("supplier","buyer","rfq","correction","review","research","document"))+'</select></label>'+''.join(field(k,"",k=="message") for k in ("name","email","country_code","application","message"))+'<label class="honeypot">Leave blank <input name="website" tabindex="-1" autocomplete="off"></label><label><input type="checkbox" name="consent" value="yes" required> I consent to private processing for this request. Publication requires separate approval.</label><button>Submit privately</button></form>'
        return page(h,"Contribute",body,p,True)
    if p == "/country-directory":
        from country_sourcing import COUNTRIES
        with db() as c:
            totals = {r["country_code"]:r["total"] for r in c.execute(
                "SELECT country_code,count(*) AS total FROM records WHERE status='published' AND country_code IS NOT NULL GROUP BY country_code").fetchall()}
        body = '<h1>Country and territory directory</h1><p>Browse available buying guides and published local records. A guide does not confirm local supplier availability.</p><div class="grid">'
        for code,name in countries():
            market = code.lower()
            count = totals.get(code,0)
            if not count and market not in COUNTRIES:
                continue
            body += '<article class="tile"><h2>'+e(name)+'</h2>'
            if count:
                body += f'<p><a href="/country-directory/{market}">Published records ({count})</a></p>'
            if market in COUNTRIES:
                body += f'<p><a href="/sourcing/{market}">Sourcing guide for {e(name)}</a></p>'
            body += '</article>'
        return page(h,"Country and territory directory",body+'</div><p>Other markets are pending evidence review. <a href="/guides/buyer-rfq">Prepare an international inquiry</a>.</p>',p)
    if re.fullmatch("/country-directory/[a-z]{2}",p):
        from country_sourcing import COUNTRIES
        code=p[-2:].upper()
        name=dict(countries()).get(code)
        if not name:
            h.reply(404,"Unknown country","text/plain")
            return True
        rs=listing(country=code)
        body='<h1>Fragrance oils in '+e(name)+'</h1>'
        if code.lower() in COUNTRIES:
            body += f'<p><a href="/sourcing/{code.lower()}">Read the sourcing guide for {e(name)}</a></p>'
        if rs:
            body += '<div class="grid">'+cards(rs[:24])+'</div>'
            if len(rs)>24:
                body += f'<p><a href="/search?country={code}&amp;page=2">More records</a></p>'
        else:
            body += '<p>There are no published local profiles here yet. <a href="/guides/supplier-verification">Check a supplier independently</a>.</p>'
        body += '<p><a href="/country-directory">Browse covered markets</a></p>'
        return page(h,"Fragrance oils in "+name,body,p,not rs)
    if p=="/api/v1/buyers":return api(h,{"buyers":listing("buyers",one(a,"q")[:150],one(a,"country").upper()[:2])[:24]})
    if p=="/match":
        app=one(a,"application")[:100].strip();country=one(a,"country").upper()[:2];rs=matching(app,country) if app or country else []
        body='<h1>Find a supplier</h1><p>Exact application and market matching from reviewed company profiles. Not a ranking or guarantee of availability.</p><form method="get" class="filter">'+field("application",app)+field("country",country)+'<button>Find</button></form><div class="grid">'+cards(rs)+'</div><p><a href="/submit">Submit private sourcing request</a></p>'
        if not enabled():
            body = body.replace('<a href="/submit">Submit private sourcing request</a>','<a href="/guides/buyer-rfq">Prepare a sourcing request</a>')
        return page(h,"Supplier matching",body,p,True)
    if p=="/tools":
        body='<h1>Professional fragrance tools</h1><p>Arithmetic and educational utilities; never substitutes for mixture-specific safety assessments.</p><form action="/tools" method="get"><label>Basis<select name="mode"><option value="finished">Final mixture mass</option><option value="wax">Fragrance relative to wax mass</option><option value="dilution">Dilution by final mass</option></select></label>'+field("mass",one(a,"mass","1000"))+field("pct",one(a,"pct","10"))+field("price",one(a,"price","0"))+'<p>Mass in grams, percentage by weight, optional fragrance price per kg in your chosen currency.</p><button>Calculate</button></form>'
        if "mode" in a:
            try:
                r=calculate(one(a,"mode"),float(one(a,"mass")),float(one(a,"pct")),float(one(a,"price","0")));body+='<aside>'+''.join('<p>'+e(k.replace("_"," "))+': '+e(v)+'</p>' for k,v in r.items())+'</aside>'
            except ValueError as ex:body+='<p>'+e(ex)+'</p>'
        return page(h,"Professional calculators",body,p,bool(a))
    if p=="/market-data":
        rs=observations();body='<h1>Wholesale price observations</h1><p>USD per kg, last 90 days, grouped by country, application and comparable terms; minimum three distinct source organizations. Not a market-wide price estimate.</p>'+(''.join('<article class="tile">'+profile_data({})+'<h2>'+e(r["country_code"])+' · '+e(r["application"])+'</h2><p>Mean USD/kg '+e(r["mean_usd_per_kg"])+' · '+e(r["sources"])+' sources · '+e(r["terms"])+'</p><p>'+e(r["period_start"])+' to '+e(r["period_end"])+'</p></article>' for r in rs) or '<p>Insufficient reviewed observations for publication.</p>')
        return page(h,"Wholesale price observations",body,p,not rs)
    if p=="/sources":
        from content import SOURCE_REVIEW
        body=('<h1>Authoritative reference directory</h1><p>Use these sources to check the scope of a claim, the product category and the market it concerns. Each publisher sets its own reuse conditions.</p>'
              '<p>Seven references cross-checked on <time>'+e(SOURCE_REVIEW["checked"])+'</time> by '+e(SOURCE_REVIEW["review"])+'. A source check does not certify a product or establish legal compliance.</p>')+''.join('<article class="tile"><h2><a href="'+e(u)+'">'+e(t)+'</a></h2><p>'+e(d)+'</p></article>' for t,u,d in SOURCES)
        body+='<h2>How to check a claim</h2><p>These source notes describe how to use the linked references. Independent technical review is pending.</p>'
        for ref in SOURCE_REVIEW["records"]:
            body+='<section id="'+e(ref["slug"])+'"><h3>'+e(ref["question"])+'</h3><p>'+e(ref["explanation"])+'</p><p><a href="'+e(ref.get("tutorial",ref["reference"]))+'">'+e(ref["title"])+'</a>'
            if ref.get("additional_url"):
                body+=' · <a href="'+e(ref["additional_url"])+'">'+e(ref["additional_title"])+'</a>'
            body+='</p></section>'
        return page(h,"Sources and references",body,p)
    if p=="/api/v1/export":
        try:n=max(0,int(one(a,"after","0")))
        except ValueError:return api(h,{"error":"Invalid cursor"},400)
        with db() as c:rs=c.execute("SELECT id,kind,slug,title,summary,source_url,source_title,evidence_status,reviewer,reviewed_at,updated_at FROM records WHERE status='published' AND id>%s ORDER BY id LIMIT 201",(n,)).fetchall()
        return api(h,{"records":rs[:200],"next_after":rs[199]["id"] if len(rs)>200 else None,"license_note":"Source rights apply; no blanket license for third-party data."})
    if p.startswith("/api/v1/record/"):
        parts=p.split("/")
        r=get_record(parts[-2],parts[-1]) if len(parts)==6 and parts[-2] in SECTIONS else None
        return api(h,r if r else {"error":"Not found"},200 if r else 404)
    if p=="/api/v1/match":return api(h,{"matches":matching(one(a,"application")[:100],one(a,"country").upper()[:2]),"note":"Reviewed profile match, not endorsement."})
    if p=="/api/v1/market":return api(h,{"observations":observations()})
    if p=="/openapi.json":
        from mcp_api import openapi
        return api(h,openapi())
    if p=="/api/mcp":h.reply(405,"POST JSON-RPC only","text/plain");return True
    if p=="/mcp-info":return page(h,"Experimental MCP","<h1>Experimental read-only MCP</h1><p>Endpoint /api/mcp. JSON-RPC; 2025-11-25 compatibility implementation. External client interoperability has not been certified. Public reviewed data only.</p>",p)
    return False
def read_body(h,limit):
    if h.headers.get("Transfer-Encoding"):raise ValueError("Chunked requests are not supported")
    n=int(h.headers.get("Content-Length","0"))
    if not 0<n<=limit:raise ValueError("Invalid request size")
    return h.rfile.read(n)
def form(h,limit=2_000_000):
    if h.headers.get_content_type()!="application/x-www-form-urlencoded":raise ValueError("Invalid content type")
    a=parse_qs(read_body(h,limit).decode(),keep_blank_values=True,max_num_fields=100)
    return {k:v[0] for k,v in a.items()}
def post(h):
    path=urlsplit(h.path).path.rstrip("/")
    origin=h.headers.get("Origin")
    if origin and origin!=SITE:return h.reply(403,"Origin rejected","text/plain")
    if path=="/api/mcp":
        from mcp_api import handle
        try:return handle(h,json.loads(read_body(h,128000)))
        except (ValueError,UnicodeError):return api(h,{"jsonrpc":"2.0","id":None,"error":{"code":-32700,"message":"Invalid request"}},400)
    if path=="/submit":
        if not enabled():return h.reply(404,"Not found","text/plain")
        try:
            r=form(h,24000)
            if r.get("website") or r.get("consent")!="yes" or r.get("type") not in ("supplier","buyer","rfq","correction","review","research","document"):raise ValueError()
            name=r.get("name","").strip();email=r.get("email","").strip();msg=r.get("message","").strip();country=r.get("country_code","").upper().strip()
            if not 1<=len(name)<=150 or not 3<=len(email)<=254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",email) or not 10<=len(msg)<=5000 or (country and country not in dict(countries())):raise ValueError()
            with db() as c:c.execute("INSERT INTO inbox(type,name,email,country_code,application,message,consent) VALUES (%s,%s,%s,%s,%s,%s,true)",(r["type"],name,email,country or None,r.get("application","")[:100],msg))
            return page(h,"Submission received","<h1>Received privately</h1><p>Your request is pending moderation. It has not been published.</p>","/submit",True)
        except (ValueError,UnicodeError):return h.reply(400,"Invalid submission","text/plain")
    if not path.startswith("/admin/"):return h.reply(404,"Not found","text/plain")
    if not admin_ok(h):return
    if origin!=SITE:return h.reply(403,"Origin required","text/plain")
    try:
        r=form(h)
        if not hmac.compare_digest(r.get("csrf",""),csrf(h)):return h.reply(403,"CSRF rejected","text/plain")
        from staff import may_write
        if not may_write(h.staff["role"],path,r):return h.reply(403,"Insufficient role","text/plain")
        if path=="/admin/import":save_rows(parse_import(r["data"].encode(),r["format"]),actor(h))
        elif path=="/admin/edit":edit_draft(r,actor(h))
        elif path=="/admin/transition":
            if r["action"]=="publish" and r.get("confirm")!="yes":raise ValueError("Review required")
            transition(r["slug"],actor(h),r["action"],r.get("buyer_consent")=="yes",proof=r.get("consent_sha256"),signed=r.get("consent_date"))
        elif path=="/admin/inbox":
            if r["status"] not in ("reviewing","closed"):raise ValueError("Invalid status")
            with db() as c:
                x=c.execute("UPDATE inbox SET status=%s WHERE id=%s RETURNING id",(r["status"],int(r["id"]))).fetchone()
                if not x:raise ValueError("Unknown request")
                c.execute("INSERT INTO moderation_events(inbox_id,actor,action) VALUES (%s,%s,%s)",(x["id"],actor(h),r["status"]))
        elif path=="/admin/market":
            from decimal import Decimal
            v=Decimal(r["price_usd_per_kg"]);day=date.fromisoformat(r["observed_on"])
            if r.get("confirm")!="yes" or not v.is_finite() or not 0<v<=1e9 or day>date.today() or r["country_code"] not in dict(countries()) or not r["source_url"].startswith("https://") or not all(r[k].strip() for k in ("application","terms","source_title","source_organization")):raise ValueError("Invalid observation")
            with db() as c:c.execute("""INSERT INTO market_observations(country_code,application,price_usd_per_kg,observed_on,source_url,source_title,source_organization,terms,reviewed_by,reviewed_at,public_permission) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,now(),true)""",(r["country_code"],r["application"][:100],v,day,r["source_url"],r["source_title"],r["source_organization"],r["terms"],actor(h)))
        elif path in ("/admin/source","/admin/relation","/admin/document"):
            with db() as c:
                x=c.execute("SELECT id FROM records WHERE slug=%s AND status='draft' FOR UPDATE",(r["slug"],)).fetchone()
                if not x:raise ValueError("Draft required")
                if path=="/admin/source":
                    if r.get("confirm")!="yes" or not r["url"].startswith("https://") or not all(r[k].strip() for k in ("title","claim","license")):raise ValueError("Source review required")
                    c.execute("INSERT INTO record_sources(record_id,url,title,publisher,license,claim) VALUES (%s,%s,%s,%s,%s,%s)",(x["id"],r["url"],r["title"],r["publisher"],r["license"],r["claim"]))
                elif path=="/admin/relation":
                    y=c.execute("SELECT id FROM records WHERE slug=%s",(r["target_slug"],)).fetchone();z=c.execute("SELECT id FROM record_sources WHERE id=%s AND record_id=%s",(int(r["evidence_id"]),x["id"])).fetchone()
                    if not y or not z or not r["relation"].strip():raise ValueError("Target and claim evidence required")
                    c.execute("INSERT INTO record_relations(source_id,target_id,relation,evidence_id) VALUES (%s,%s,%s,%s)",(x["id"],y["id"],r["relation"][:100],z["id"]))
                else:
                    if r.get("confirm")!="yes" or r["verification"] not in ("unverified","issuer-confirmed","independent-reviewed") or not all(r[k].strip() for k in ("issuer","document_type")) or (r["source_url"] and not r["source_url"].startswith("https://")):raise ValueError("Document evidence required")
                    c.execute("INSERT INTO documents(record_id,document_type,issuer,batch_reference,source_url,issued_at,expires_at,verification) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",(x["id"],r["document_type"],r["issuer"],r["batch_reference"],r["source_url"] or None,r["issued_at"] or None,r["expires_at"] or None,r["verification"]))
                c.execute("INSERT INTO revisions(record_id,actor,action,snapshot) VALUES (%s,%s,%s,%s::jsonb)",(x["id"],actor(h),path.split("/")[-1],json.dumps({"record_id":x["id"],"action":path})))
        else:return h.reply(404,"Not found","text/plain")
        return page(h,"Saved","<h1>Saved</h1><a href='/admin'>Return to editorial dashboard</a>","/admin",True)
    except (ValueError,KeyError,ArithmeticError,UnicodeError):return h.reply(400,"Invalid input or publication gate not satisfied","text/plain")
    except Exception:
        import psycopg
        if isinstance(__import__("sys").exc_info()[1],psycopg.IntegrityError):return h.reply(409,"Duplicate or invalid record; transaction rolled back","text/plain")
        raise

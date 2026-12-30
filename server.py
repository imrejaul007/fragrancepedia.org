from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qs, quote
from html import escape
import json, os, re, logging
from content import SECTIONS, SOURCES, POLICIES
import ui
import hashlib
from pathlib import Path

ASSETS = {"/"+name: (Path(__file__).parent/name).read_bytes() for name in ("style.css","navigation.js")}
VERSIONS = {path:path+"?v="+hashlib.sha256(body).hexdigest()[:16] for path,body in ASSETS.items()}
STYLE_LINK = '<link rel="stylesheet" href="'+VERSIONS["/style.css"]+'">'
NAV_SCRIPT = '<script defer src="'+VERSIONS["/navigation.js"]+'"></script>'


SITE = os.environ.get("SITE_URL","https://fragrancepedia.org").rstrip("/")
def db():
    import psycopg
    from psycopg.rows import dict_row
    return psycopg.connect(connect_timeout=4,row_factory=dict_row)
def e(value):
    return escape(str(value),quote=True)
def json_safe(value):
    return json.dumps(value,default=str,ensure_ascii=False).replace("<","\\u003c")
def listing(kind=None,q="",country="",page=1):
    # Intentionally exclude private attributes, buyer contacts and drafts from public results.
    sql = """SELECT id,slug,kind,title,summary,country_code,source_url,source_title,evidence_status,reviewer,reviewed_at,updated_at FROM records WHERE status='published'"""
    params=[]
    if kind:
        sql+=" AND kind=%s";params.append(kind)
    if country:
        sql+=" AND country_code=%s";params.append(country)
    if q:
        sql+=" AND to_tsvector('simple',coalesce(title,'') || ' ' || coalesce(summary,'') || ' ' || coalesce(body,'')) @@ plainto_tsquery('simple',%s)";params.append(q)
    sql+=" ORDER BY title,id LIMIT 25 OFFSET %s";params.append((page-1)*24)
    with db() as c:
        return c.execute(sql,params).fetchall()
def details(kind,slug):
    with db() as c:
        return c.execute("""SELECT id,slug,kind,title,summary,body,country_code,source_url,source_title,evidence_status,reviewer,reviewed_at,updated_at FROM records WHERE status='published' AND kind=%s AND slug=%s""",(kind,slug)).fetchone()
def cards(rows):
    return "".join('<article class="tile"><span class="eyebrow">'+e(SECTIONS[r["kind"]][0])+'</span><h2><a href="/'+e(r["kind"])+'/'+e(r["slug"])+'">'+e(r["title"])+'</a></h2><p>'+e(r["summary"])+'</p><small>'+e(r["evidence_status"])+' · '+e(r["country_code"] or "Global")+'</small></article>' for r in rows) or '<div class="empty">No published records match yet. <a href="/sourcing">Explore country guides</a> or <a href="/guides/supplier-verification">learn how to check a supplier</a>.</div>'
def shell(title,desc,path,body,noindex=False,schema=None,crumbs=None,edition=None):
    from discovery import graph,meta,breadcrumb_html
    from publication import excerpt, note
    if not noindex:
        body += note(path)
    public=not path.startswith(("/admin","/exchange","/submit"))
    if public and not noindex:body=ui.illustrate(path,body)
    if crumbs:body=breadcrumb_html(crumbs)+body
    extra=meta(title,desc,path,noindex)
    if public and not noindex and os.getenv("FP_WEBMCP_ENABLED")=="1":extra+='<script defer src="/webmcp.js"></script>'
    structured=graph(path,title,desc,schema,crumbs)
    if edition:
        from localization import chrome
        language,skip,header,footer=chrome(edition)
    else:
        language,skip,header,footer='lang="en"','Skip to content',ui.header(path),ui.footer()
    return '<!doctype html><html '+language+'><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+e(title)+' | Fragrancepedia</title><meta name="description" content="'+e(excerpt(desc))+'"><link rel="canonical" href="'+e(SITE+path)+'"><meta name="robots" content="'+('noindex,follow' if noindex else 'index,follow')+'">'+STYLE_LINK+NAV_SCRIPT+extra+'<script type="application/ld+json">'+json_safe(structured)+'</script></head><body><a class="skip-link" href="#main">'+e(skip)+'</a>'+header+'<main id="main" class="'+('home' if path=='/' and not noindex else 'inner')+'">'+body+'</main>'+footer+'</body></html>'
def source_cards():
    return ''.join('<article class="tile"><h2><a href="'+e(url)+'">'+e(title)+'</a></h2><p>'+e(desc)+'</p></article>' for title,url,desc in SOURCES)
def homepage(published=()):
    return shell("Fragrance Oil Encyclopedia, Guides and Calculators",
                 "Explore fragrance oil guides, aroma compounds, formulation calculators and country sourcing checklists.",
                 "/",ui.home(published))

class Handler(BaseHTTPRequestHandler):
    def log_request(self, code="-", size="-"):
        # Keep raw query text and individual URLs out of the application access log.
        path = urlsplit(self.path).path if hasattr(self,"path") else ""
        section = path.strip("/").split("/",1)[0]
        public = set(SECTIONS) | {"materials","guides","glossary","answers","search","sourcing","calculators","api",""}
        event = {"event":"http", "section":section if section in public else "other", "status":str(code)}
        if hasattr(self,"retrieval"):
            event["retrieval"]=self.retrieval
        print(json_safe(event),flush=True)

    def reply(self,status,body,typ="text/html; charset=utf-8"):
        if status >= 400 and self.path.startswith(("/api/v1/","/api/v2/")) and not typ.startswith("application/json"):
            message = body if typ == "text/plain" and isinstance(body,str) else ("Unknown endpoint" if status == 404 else "Request failed")
            body,typ = json_safe({"error":message}),"application/json"
        elif status == 404 and typ == "text/plain" and self.path.startswith(("/guides/", "/glossary/", "/calculators/", "/sourcing/", "/studies/")):
            body = shell("Page not found","Search the library.",urlsplit(self.path).path,
                         '<h1>Page not found</h1><p><a href="/guides">Guides</a> · <a href="/glossary">Glossary</a> · <a href="/#q">Search the library</a></p>', True)
            typ = "text/html; charset=utf-8"
        payload=body if isinstance(body,bytes) else body.encode("utf-8")
        private = self.path.startswith(("/admin","/submit","/claim-profile","/api/mcp","/exchange"))
        cache = "no-store" if private else "no-cache"
        etag = None
        if status == 200 and not private and self.command in ("GET","HEAD"):
            if self.path in VERSIONS.values():
                cache = "public, max-age=31536000, immutable"
            elif typ.startswith("image/"):
                cache = "public, max-age=86400"
            if not self.path.startswith(("/api/", "/healthz", "/search")):
                etag = 'W/"'+hashlib.sha256(payload).hexdigest()+'"'
                supplied = self.headers.get("If-None-Match","").split(",")
                if any(v.strip().removeprefix("W/") in ("*",etag[2:]) for v in supplied):
                    status = 304
        self.send_response(status)
        if status != 304:
            self.send_header("Content-Type",typ)
            self.send_header("Content-Length",str(len(payload)))
        if etag:
            self.send_header("ETag",etag)
        if self.path.startswith(("/api/","/admin","/exchange","/submit","/claim-profile","/healthz")):
            self.send_header("X-Robots-Tag","noindex")
        self.send_header("Cache-Control",cache)
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","strict-origin-when-cross-origin")
        self.send_header("X-Frame-Options","DENY")
        self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self' 'unsafe-inline'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'")
        self.end_headers()
        if self.command!="HEAD" and status!=304:self.wfile.write(payload)
    def do_HEAD(self):self.do_GET()
    def do_GET(self):
        try:self.route()
        except (BrokenPipeError,ConnectionResetError):pass
        except Exception:
            logging.exception("GET failed")
            self.reply(503,shell("Temporarily unavailable","Please retry later.","/",'<h1>Temporarily unavailable</h1><p>The knowledge database cannot be reached right now.</p>',True))
    def do_POST(self):
        from platform_ext import post
        from exchange import post as exchange_post
        from profile_claims import post as claim_post
        try:
            if not claim_post(self) and not exchange_post(self):post(self)
        except (BrokenPipeError,ConnectionResetError): pass
        except Exception:
            logging.exception("POST failed")
            self.reply(503,"Request could not be completed","text/plain")
    def route(self):
        u=urlsplit(self.path);p=u.path.rstrip("/") or "/"
        if u.path!=p and u.path.startswith("/") and not u.path.startswith("//"):
            self.send_response(308);self.send_header("Location",SITE+p+("?" + u.query if u.query else ""));self.send_header("Content-Length","0");self.end_headers();return
        if p in ("/countries","/fragrances"):
            target = "/"+ui.section_path(p[1:])
            self.send_response(308)
            self.send_header("Location",SITE+target+("?" + u.query if u.query else ""))
            self.send_header("Content-Length","0")
            self.end_headers()
            return
        if p in ASSETS:
            mime = "text/css" if p.endswith(".css") else "application/javascript"
            return self.reply(200,ASSETS[p],mime+"; charset=utf-8")
        if ui.serve_art(self,p):return
        def invalid_query(message):
            if p.startswith("/api/"):
                return self.reply(400,json_safe({"error":message}),"application/json")
            return self.reply(400,message,"text/plain")
        try:
            a=parse_qs(u.query,max_num_fields=50,keep_blank_values=p.startswith(("/calculators/","/api/v1/calculate/")))
        except ValueError:
            return invalid_query("Too many query parameters")
        q=a.get("q",[""])[0][:150].strip();country=a.get("country",[""])[0].upper()
        try:page=max(1,min(500,int(a.get("page",["1"])[0])))
        except ValueError:page=1
        if country and not re.fullmatch("[A-Z]{2}",country):return invalid_query("Invalid country")
        from country_sourcing import get as sourcing_get
        if sourcing_get(self,p,a):return
        from research_registry import get as studies_get
        if studies_get(self,p,a):return
        from profile_claims import get as claim_get
        if claim_get(self,p,a):return
        from learning import faq
        if faq(self,p,a):return
        from knowledge import get as knowledge_get
        if knowledge_get(self,p,a):return
        from materials import get as materials_get
        if materials_get(self,p,a):return
        from catalogue import get as catalogue_get
        if catalogue_get(self,p,a):return
        from discovery import get as discovery_get
        if discovery_get(self,p,a):return
        from reference_library import get as reference_get
        if reference_get(self,p,a):return
        from professional_tools import get as calculator_get
        if calculator_get(self,p,a):return
        from data_sources import get as data_get
        if data_get(self,p,a):return
        from localization import get as localized_get
        if localized_get(self,p,a):return
        from exchange import get as exchange_get
        if exchange_get(self,p,a):return
        from platform_ext import get_extra
        if get_extra(self,p,a): return
        if p=="/healthz":
            with db() as c:c.execute("SELECT count(*) FROM records").fetchone()
            return self.reply(200,'{"status":"ok"}',"application/json")
        if p=="/robots.txt":
            from discovery import robots
            return self.reply(200,robots(),"text/plain")
        if p=="/llms.txt":return self.reply(200,"# Fragrancepedia\n> Source-linked fragrance oil knowledge initiative. Not a certification or ranking authority without independent evidence.\n- "+SITE+"/faq\n- "+SITE+"/research\n- "+SITE+"/guides\n- "+SITE+"/sourcing\n- "+SITE+"/reading-trade-data\n- "+SITE+"/materials\n- "+SITE+"/materials/check\n- "+SITE+"/developers\n- "+SITE+"/editorial\n- "+SITE+"/transparency\n- "+SITE+"/sitemap.xml\n","text/plain")
        if p=="/sitemap.xml":
            with db() as c: chunks=c.execute("SELECT DISTINCT (id-1)/10000 AS chunk FROM records WHERE status='published' ORDER BY chunk").fetchall()
            paths=["/sitemap-core.xml"]+["/sitemap-records-"+str(x["chunk"])+".xml" for x in chunks]
            with db() as c: tr=c.execute("SELECT DISTINCT (r.id-1)/2000 AS chunk FROM translations t JOIN records r ON r.id=t.record_id WHERE r.status='published' AND t.status='published' AND t.base_updated_at=r.updated_at ORDER BY chunk").fetchall()
            paths += ["/sitemap-lang-"+str(x["chunk"])+".xml" for x in tr]
            return self.reply(200,'<?xml version="1.0" encoding="UTF-8"?><sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+"".join("<sitemap><loc>"+e(SITE+x)+"</loc></sitemap>" for x in paths)+"</sitemapindex>","application/xml")
        # Keep the former child URLs valid for consumers using the previous sitemap.
        if re.fullmatch(r"/sitemap-(?:core|(?:records|lang)-[0-9]{1,12})\.xml",p):
            p = p.replace("/sitemap-", "/sitemaps/",1)
        if re.fullmatch(r"/sitemaps/lang-[0-9]{1,12}\.xml",p):
            from localization import sitemap_paths
            n=int(p.split("-")[-1].split(".")[0])
            with db() as c:paths=sitemap_paths(c,n*2000+1,(n+1)*2000)
            return self.reply(200,'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+"".join("<url><loc>"+e(SITE+x)+"</loc></url>" for x in paths)+"</urlset>","application/xml")
        if p=="/sitemaps/core.xml" or re.fullmatch(r"/sitemaps/records-[0-9]{1,12}\.xml",p):
            with db() as c:
                if p=="/sitemaps/core.xml":
                    kinds=c.execute("SELECT DISTINCT kind FROM records WHERE status='published'").fetchall()
                    countries=c.execute("SELECT DISTINCT country_code FROM records WHERE status='published' AND country_code IS NOT NULL").fetchall()
                    paths=["/","/developers","/tools","/sources","/country-directory","/supplier-evaluations","/calculators","/mcp-info"]
                    from localization import editions
                    languages = editions(c)
                    if languages:
                        paths += ["/languages"]+["/lang/"+lang for lang in languages]
                    if c.execute("SELECT 1 FROM public_trade_indicators LIMIT 1").fetchone():
                        paths.append("/trade-statistics")
                    studies = c.execute("SELECT slug FROM public_research_protocols ORDER BY slug").fetchall()
                    if studies:
                        paths += ["/studies"] + ["/studies/"+r["slug"] for r in studies]
                    from country_sourcing import sitemap_paths as sourcing_paths
                    paths += sourcing_paths()
                    from glossary_data import TERMS
                    paths += ["/faq","/research","/glossary","/answers"]+["/glossary/"+k for k in TERMS]
                    from reference_library import GUIDE_DATA
                    paths += ["/guides"]+["/guides/"+k for k in GUIDE_DATA]
                    from materials import DATA
                    paths += ["/materials","/materials/check"] + ["/materials/" + slug for slug in DATA]
                    from professional_tools import TOOLS
                    paths += ["/calculators/"+k for k in TOOLS]+["/"+k for k in POLICIES]+["/"+ui.section_path(x["kind"]) for x in kinds if x["kind"] not in ("countries","research")]+["/country-directory/"+x["country_code"].lower() for x in countries]
                else:
                    n=int(p.split("-")[-1].split(".")[0])
                    rs=c.execute("SELECT kind,slug,updated_at FROM records WHERE status='published' AND id BETWEEN %s AND %s ORDER BY id",(n*10000+1,(n+1)*10000)).fetchall()
                    paths=["/"+r["kind"]+"/"+r["slug"] for r in rs]
                    return self.reply(200,'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+ "".join("<url><loc>"+e(SITE+"/"+r["kind"]+"/"+r["slug"])+"</loc><lastmod>"+e(r["updated_at"].isoformat())+"</lastmod></url>" for r in rs)+"</urlset>","application/xml")
            from publication import REVISED
            def entry(x):
                date = "<lastmod>"+REVISED[x]+"</lastmod>" if x in REVISED else ""
                return "<url><loc>"+e(SITE+x)+"</loc>"+date+"</url>"
            return self.reply(200,'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+"".join(entry(x) for x in paths)+"</urlset>","application/xml")
        if p == "/":
            try:
                with db() as c:
                    kinds = [r["kind"] for r in c.execute("SELECT DISTINCT kind FROM records WHERE status='published'").fetchall()]
            except Exception:
                logging.exception("Homepage directory unavailable")
                kinds = []
            return self.reply(200,homepage(kinds))
        if p=="/developers":return self.reply(200,shell("Open data and API","Public source-attributed records.","/developers",'<h1>Open data & API</h1><p>Use <a href="/api/v2/materials?page=1">paged compound results</a> for 24 identities per request. Browse <a href="/api/v1/faq">FAQ entries with references</a> or filter with <a href="/api/v1/faq?q=IFRA">a question keyword</a>. Follow has_more until false. The <a href="/api/v1/materials">full export</a> includes notes and sources.</p><p>Read <a href="/api/v1/coverage?country=US">US coverage and review dates</a> or <a href="/api/v1/coverage">all markets</a>. Explore <a href="/api/v1/sourcing?country=ng">sourcing guidance for Nigeria</a>. These are buyer research notes. For calculations, supply every parameter exactly once. See the <a href="/api/v1/calculate/finished-load?finished_g=1234&amp;percent=7">finished mass example</a> and OpenAPI input names.</p><p><a href="/trade-statistics">Trade statistics</a> and <a href="/api/v1/trade-statistics?reporter=ARE&amp;year=2024&amp;flow=M&amp;classification=H6">sample JSON query</a> cover reviewed HS 330290 observations only. Filter by reporter (ISO alpha-3), year, flow (M imports or X exports) and classification (H0 to H6). Start at page 1 and check has_more. Each page holds up to 24 observations. Empty results do not imply zero trade.</p><p><a href="/trade-statistics/compare">Compare consecutive years</a> with <a href="/api/v1/trade-statistics/compare?reporter=ARE&amp;year=2025&amp;flow=M&amp;classification=H6">the comparison API</a> or MCP compare_trade_years. Supply reporter, later year, flow and classification. Check status before using the percentage. Only matched pairs with a nonzero base have one.</p><p>Search <a href="/api/v1/materials?q=121-33-5">/api/v1/materials?q=121-33-5</a> by name, CAS number, formula or full Standard InChIKey. Retrieve one entry at <a href="/api/v1/materials/vanillin">/api/v1/materials/vanillin</a>. Each entry links to its NIST identity source. <a href="/materials/check">Check a name and CAS number</a> with <a href="/api/v1/materials/check?name=Vanillin&amp;cas=121-33-5">the identity API</a> or MCP check_compound_identity. Pass name and cas as strings. Only match indicates both point to one listed record.</p><p>GET <a href="/api/v1/records">/api/v1/records</a> supports kind, q, country (ISO alpha-2), and page. Up to 24 records per page. Public reviewed records only; underlying source licenses apply.</p><p>Machine access does not constitute certification. See <a href="/openapi.json">OpenAPI</a>, <a href="/api/v1/export">public JSON export</a> and <a href="/mcp-info">experimental MCP interface</a>.</p>'))
        if p in ["/"+k for k in POLICIES]:
            from publication import policy_details
            from platform_ext import enabled
            t,d=POLICIES[p[1:]]
            return self.reply(200,shell(t,d,p,"<h1>"+e(t)+"</h1><p>"+e(d)+"</p>"+policy_details(p[1:],enabled())))
        if p=="/api/v1/records":
            kind=a.get("kind",[""])[0]
            if kind and kind not in SECTIONS:return self.reply(400,'{"error":"invalid kind"}',"application/json")
            rs=listing(kind or None,q,country,page)
            return self.reply(200,json_safe({"records":rs[:24],"page":page,"has_more":len(rs)>24}),"application/json")
        if p=="/search" or p[1:] in SECTIONS:
            kind=None if p=="/search" else p[1:];t,d=SECTIONS.get(kind,("Search","Search the reviewed knowledge base"));rs=listing(kind,q,country,page)
            form='<form class="filter" method="get"><label>Search <input name="q" value="'+e(q)+'" maxlength="150"></label><label>Country code <input name="country" maxlength="2" value="'+e(country)+'" placeholder="AE"></label><button>Filter</button></form>'
            from discovery import pagination
            canonical,noindex=pagination(p,page,q,country,bool(rs))
            if page>1 and not rs:return self.reply(404,shell("Page not found","No more records",p,"<h1>No more records</h1>",True))
            guide_results=""
            if kind=="research" and page==1 and not q and not country:
                from learning import research
                noindex=False
                guide_results=research()
                form=""
                if rs:
                    guide_results+='<h2>Published research records</h2>'
            if kind in ("suppliers","manufacturers"):
                form += '<aside>Country codes identify a documented business presence. Confirm the invoicing entity, manufacturing site and dispatch address separately. Catalogue claims come from the businesses. <a href="/guides/supplier-verification">Check a supplier</a> · <a href="/sourcing">Country guides</a> · <a href="/transparency">Disclosures</a></aside>'
            elif kind == "buyers":
                form += '<p><a href="/buyer-listing">How to authorize, correct or withdraw a buyer listing</a></p>'
            if p=="/search" and q and not country and page==1:
                from reference_library import search
                guides=search(q)[:12]
                from country_sourcing import COUNTRIES, matching_country
                region = matching_country(q)
                if region:
                    guide_results += '<p><a href="/sourcing/'+region+'">Sourcing guidance for '+e(COUNTRIES[region]["country"])+'</a></p>'
                if not rs and re.search(r"\b(?:suppliers?|buyers?|wholesalers?|manufacturers?|distributors?|vendors?|fragrance houses?)\b",q,re.I):
                    from country_sourcing import directory_suggestion
                    related = directory_suggestion(q, region, listing, cards)
                    guide_results += related or '<aside>No published business records match this search. The resources below are educational.</aside>'
                from knowledge import glossary_search, tokens
                terms=glossary_search(q)[:6]
                guide_block = term_block = ""
                if guides:guide_block='<h2>Reference guides</h2><div class="grid">'+''.join('<article class="tile"><h3><a href="/guides/'+e(g["slug"])+'">'+e(g["title"])+'</a></h3><p>'+e(g["answer"])+'</p></article>' for g in guides)+'</div>'
                if terms:term_block='<h2>Glossary</h2><div class="grid">'+''.join('<article class="tile"><h3><a href="/glossary/'+e(r["slug"])+'">'+e(r["title"])+'</a></h3><p>'+e(r["definition"])+'</p></article>' for r in terms)+'</div>'
                definition = terms and tokens(q)==tokens(terms[0]["title"])
                guide_results += term_block+guide_block if definition else guide_block+term_block
            if not country and page == 1 and (kind in ("chemicals","ingredients","encyclopedia") or (kind is None and q)):
                from materials import search as compounds, cards as compound_cards
                hits = compounds(q)
                if hits:
                    guide_results = ('<h2>Aroma compounds</h2>' + compound_cards(hits[:12] if q else hits[:4])
                                     + '<p><a href="/materials' + ('?q='+quote(q) if q else '') + '">Browse and compare compounds ('+str(len(hits))+')</a></p>' + guide_results)
            if p=="/search" and q and page==1:
                self.retrieval = "records" if rs else "references" if 'href="' in guide_results else "empty"
            if p=="/search" and q and not rs and not guide_results:
                guide_results = '<aside>No matching reference found. Try a shorter name or CAS number, or <a href="/guides">browse guides</a>.</aside>'
            links="";base=(("?q="+quote(q)+"&amp;") if q else "?")+("country="+quote(country)+"&amp;" if country else "")+"page="
            if page>1:links+='<a href="'+base+str(page-1)+'">Previous</a> '
            if len(rs)>24:links+='<a href="'+base+str(page+1)+'">Next</a>'
            records = ('<h2>Directory and encyclopedia records</h2><div class="grid">'+cards(rs[:24])+'</div>') if rs or not guide_results else ''
            return self.reply(200,shell(t,d,canonical,'<span class="eyebrow">Fragrancepedia directory</span><h1>'+e(t)+'</h1><p>'+e(d)+'</p>'+form+guide_results+records+'<div class="actions">'+links+'</div>',noindex,crumbs=[("Home","/"),(t,p)]))
        parts=p.strip("/").split("/")
        if len(parts)==2 and parts[0] in SECTIONS:
            r=details(*parts)
            if r:
                from platform_ext import profile_extras
                body='<span class="eyebrow">'+e(SECTIONS[r["kind"]][0])+' · FP-'+str(r["id"])+'</span><h1>'+e(r["title"])+'</h1><p>'+e(r["summary"])+'</p><div class="article-body">'+e(r["body"])+'</div><aside><strong>Evidence:</strong> '+e(r["evidence_status"])+'<br>Reviewed by '+e(r["reviewer"])+' · '+e(r["reviewed_at"].date())+'<br>Source: <a href="'+e(r["source_url"])+'">'+e(r["source_title"])+'</a></aside>'
                from profile_claims import ORG_KINDS
                from platform_ext import enabled
                if r["kind"] in ORG_KINDS and enabled():body+='<p><a href="/claim-profile?slug='+quote(r["slug"])+'">Represent this business? Request verification</a></p>'
                from discovery import record_node
                from localization import alternates
                alt,lang_links=alternates(r["id"],r["kind"],r["slug"])
                if r["kind"] in ("suppliers","manufacturers"):
                    code = (r["country_code"] or "").lower()
                    from country_sourcing import COUNTRIES
                    body += '<p><a href="/'+r["kind"]+'">Browse '+r["kind"]+'</a> · <a href="/guides/supplier-verification">Supplier checks</a> · <a href="/transparency">Disclosures</a></p>'
                    if re.fullmatch("[a-z]{2}",code):
                        body += '<p><a href="/country-directory/'+code+'">Business location · '+code.upper()+'</a>'
                        if code in COUNTRIES:
                            body += ' · <a href="/sourcing/'+code+'">Sourcing in '+e(COUNTRIES[code]["country"])+'</a>'
                        body += '</p>'
                return self.reply(200,shell(r["title"],r["summary"],p,lang_links+body+profile_extras(r["id"]),schema=record_node(r,p),crumbs=[("Home","/"),(SECTIONS[r["kind"]][0],"/"+ui.section_path(r["kind"])),(r["title"],p)]).replace("</head>",alt+"</head>"))
        return self.reply(404,shell("Not found","Record not found.",p,"<h1>Page not found</h1><a href='/'>Return home</a>",True))
if __name__=="__main__":ThreadingHTTPServer(("0.0.0.0",8080),Handler).serve_forever()

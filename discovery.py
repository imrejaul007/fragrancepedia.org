"""Public discovery, entity metadata and crawler policy. No fabricated credentials."""
import os,re
from urllib.parse import urlencode,urlsplit
from datetime import datetime
from server import SITE,e,json_safe
ORG=SITE+"/#organization"
WEB=SITE+"/#website"
PRIVATE=("/admin","/exchange","/submit","/healthz")
def organization():
    return {"@type":"Organization","@id":ORG,"name":"Fragrancepedia","logo":SITE+"/art/mark.svg","url":SITE+"/","description":"Free fragrance oil education, research and trade reference project."}
def graph(path,title,description,node=None,crumbs=None):
    website={"@type":"WebSite","@id":WEB,"url":SITE+"/","name":"Fragrancepedia","publisher":{"@id":ORG}}
    page={"@type":"WebPage","@id":SITE+path+"#webpage","url":SITE+path,"name":title,"description":description,"isPartOf":{"@id":WEB}}
    from publication import REVISED
    if path in REVISED:
        page["dateModified"] = REVISED[path]
    nodes=[organization(),website,page]
    if path == "/" and not node:
        from ui import FEATURES
        node = {"@type":"ItemList","name":"Explore the library","itemListElement":[
            {"@type":"ListItem","position":i,"name":label,"url":SITE+"/"+slug}
            for i,(slug,label,_,_) in enumerate(FEATURES,1)]}
    if node:
        node=dict(node);node.pop("@context",None)
        for key in ("citation","dateModified"):
            if key in node:
                page[key]=node.pop(key)
        node.setdefault("@id",SITE+path+"#entity")
        if node.get("@type")=="FAQPage":
            page.update({k:v for k,v in node.items() if k!="@id"})
        elif node.get("@type")=="WebPage":page.update({k:v for k,v in node.items() if k not in ("@id","@type")})
        else:
            page["mainEntity"]={"@id":node["@id"]};nodes.append(node)
    if crumbs:
        bc={"@type":"BreadcrumbList","@id":SITE+path+"#breadcrumbs","itemListElement":[{"@type":"ListItem","position":i,"name":t,"item":SITE+p} for i,(t,p) in enumerate(crumbs,1)]}
        page["breadcrumb"]={"@id":bc["@id"]};nodes.append(bc)
    return {"@context":"https://schema.org","@graph":nodes}
def breadcrumb_html(crumbs):
    return '<nav class="breadcrumbs" aria-label="Breadcrumb">'+ ' / '.join('<a href="'+e(p)+'">'+e(t)+'</a>' if i<len(crumbs)-1 else '<span aria-current="page">'+e(t)+'</span>' for i,(t,p) in enumerate(crumbs))+'</nav>'
def record_node(r,path):
    from content import SECTIONS
    typ="Organization" if r["kind"] in ("suppliers","manufacturers","buyers","laboratories") else ("Brand" if r["kind"]=="brands" else ("DefinedTerm" if r["kind"] in ("ingredients","chemicals") else "WebPage"))
    node={"@type":typ,"name":r["title"],"description":r["summary"],"identifier":"FP-"+str(r["id"])}
    node.update({"dateModified":r["updated_at"].isoformat(),"citation":r["source_url"]})
    return node
def pagination(path,page,q,country,has_rows):
    args={}
    if q:args["q"]=q
    if country:args["country"]=country
    if page>1:args["page"]=page
    canonical=path+("?" + urlencode(args) if args else "")
    return canonical,not has_rows or path=="/search" or bool(q or country)
def robots():
    rules="Allow: /\nDisallow: /admin\nDisallow: /exchange\nDisallow: /submit\nDisallow: /healthz\n"
    # Search discovery and training preferences are separate. Default training opt-out.
    text="User-agent: *\n"+rules+"\nUser-agent: OAI-SearchBot\n"+rules+"\n"
    if os.getenv("FP_ALLOW_TRAINING")!="1":text+="\nUser-agent: GPTBot\nDisallow: /\n"
    return text+"\nSitemap: "+SITE+"/sitemap.xml\n"
def meta(title,description,path,noindex):
    # Keep private search terms and moderation paths out of shared link previews.
    if noindex:
        return '<link rel="icon" href="/favicon.svg" type="image/svg+xml">'
    from publication import excerpt
    from ui import GUIDE_ART
    section, _, slug = path.strip("/").partition("/")
    art = {"calculators":"lab","sourcing":"globe","country-directory":"globe",
           "trade-statistics":"globe","glossary":"book","materials":"flowers",
           "documentation":"book","studies":"lab","developers":"lab"}.get(section,"fragrance")
    if section=="guides":
        art=GUIDE_ART.get(slug,"book")
    if path == "/":
        art = "folio"
    alternate = ""
    if slug and "/" not in slug and slug not in ("compare","check"):
        endpoint = {"guides":"/api/v1/guide/", "materials":"/api/v1/materials/",
                    "sourcing":"/api/v1/sourcing?country="}.get(section)
        if endpoint:
            alternate = '<link rel="alternate" type="application/json" href="'+e(SITE+endpoint+slug)+'">'
    props = {"type":"website","site_name":"Fragrancepedia","title":title,
             "description":excerpt(description),"url":SITE+path,"image":SITE+"/art/"+art+".webp"}
    return (alternate + "".join(f'<meta property="og:{k}" content="{e(v)}">' for k,v in props.items())
            + '<meta name="twitter:card" content="summary_large_image">'
            '<link rel="alternate" type="application/rss+xml" title="Published database record updates" href="/feed.xml">'
            '<link rel="icon" href="/favicon.svg" type="image/svg+xml">')
def indexnow_key():
    k=os.getenv("FP_INDEXNOW_KEY","")
    return k if re.fullmatch("[A-Za-z0-9-]{8,128}",k) else ""
def get(h,p,a):
    key=indexnow_key()
    if key and p=="/"+key+".txt":h.reply(200,key,"text/plain");return True
    if p=="/feed.xml":
        from server import db
        from email.utils import format_datetime
        with db() as c:rows=c.execute("SELECT kind,slug,title,summary,updated_at FROM records WHERE status='published' ORDER BY updated_at DESC,id DESC LIMIT 50").fetchall()
        def clean(value):
            return e(re.sub(r"[^\x09\x0A\x0D\x20-\uD7FF\uE000-\uFFFD\U00010000-\U0010FFFF]", "", value or ""))
        items="".join("<item><title>"+clean(r["title"])+"</title><link>"+e(SITE+"/"+r["kind"]+"/"+r["slug"])+"</link><guid>"+e(SITE+"/"+r["kind"]+"/"+r["slug"])+"</guid><description>"+clean(r["summary"])+"</description><pubDate>"+e(format_datetime(r["updated_at"]))+"</pubDate></item>" for r in rows)
        h.reply(200,'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel><atom:link href="'+e(SITE+'/feed.xml')+'" rel="self" type="application/rss+xml"/><title>Fragrancepedia database record updates</title><link>'+e(SITE+"/")+'</link><description>Latest 50 published database records. Guides, glossary terms and compound revisions are separate.</description>'+items+'</channel></rss>',"application/rss+xml");return True
    if p=="/.well-known/fragrancepedia.json":
        h.reply(200,json_safe({"name":"Fragrancepedia","website":SITE,"openapi":SITE+"/openapi.json","mcp":{"url":SITE+"/api/mcp","status":"experimental read-only"},"sitemap":SITE+"/sitemap.xml","feed":SITE+"/feed.xml","editorialPolicy":SITE+"/editorial","referenceLibrary":SITE+"/guides","compoundReference":SITE+"/materials","identityCheck":SITE+"/materials/check","disclosure":SITE+"/transparency"}),"application/json");return True
    if p=="/webmcp.js":
        with open("webmcp.js") as f:h.reply(200,f.read(),"application/javascript; charset=utf-8")
        return True
    return False

"""Human-reviewed localized records; no automatic publication of machine translations."""
import json,argparse
from pathlib import Path
from server import db,e,shell,SITE,json_safe
from content import SECTIONS
LOCALES={"ar":"العربية","fr":"Français","de":"Deutsch","es":"Español","pt":"Português","it":"Italiano","pl":"Polski","ru":"Русский","hi":"हिन्दी","zh":"中文","ja":"日本語","tr":"Türkçe","id":"Bahasa Indonesia","ur":"اردو","bn":"বাংলা","sw":"Kiswahili","ha":"Hausa"}
RTL={"ar","ur"}
def save(slug,locale,data,translator):
    if locale not in LOCALES or not translator.strip():raise ValueError("Invalid locale or translator")
    t,s,b=(str(data[k]).strip() for k in ("title","summary","body"))
    if not 1<=len(t)<=240 or not 1<=len(s)<=2000 or not 1<=len(b)<=60000:raise ValueError("Invalid translation")
    with db() as c:
        r=c.execute("SELECT id,updated_at FROM records WHERE slug=%s AND status='published' FOR SHARE",(slug,)).fetchone()
        if not r:raise ValueError("Published source required")
        c.execute("""INSERT INTO translations(record_id,locale,title,summary,body,base_updated_at,translator) VALUES (%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(record_id,locale) DO UPDATE SET title=excluded.title,summary=excluded.summary,body=excluded.body,base_updated_at=excluded.base_updated_at,translator=excluded.translator,status='draft',reviewer=NULL,reviewed_at=NULL,updated_at=now()""",(r["id"],locale,t,s,b,r["updated_at"],translator))
        audit(c,r["id"],locale,translator,"draft")
def audit(c,id,locale,actor,action):
    c.execute("""INSERT INTO translation_events(record_id,locale,actor,action,snapshot) SELECT record_id,locale,%s,%s,to_jsonb(translations) FROM translations WHERE record_id=%s AND locale=%s""",(actor,action,id,locale))
def publish(slug,locale,reviewer):
    if not reviewer.strip():raise ValueError("Reviewer required")
    with db() as c:
        x=c.execute("""UPDATE translations t SET status='published',reviewer=%s,reviewed_at=now(),updated_at=now() FROM records r WHERE r.id=t.record_id AND r.slug=%s AND t.locale=%s AND r.status='published' AND t.status='draft' AND t.base_updated_at=r.updated_at AND lower(trim(t.translator))<>lower(trim(%s)) RETURNING t.record_id""",(reviewer,slug,locale,reviewer)).fetchone()
        if not x:raise ValueError("Current draft and distinct reviewer required")
        audit(c,x["record_id"],locale,reviewer,"published")
def withdraw(slug,locale,actor):
    if not actor.strip():raise ValueError("Actor required")
    with db() as c:
        x=c.execute("UPDATE translations t SET status='withdrawn',updated_at=now() FROM records r WHERE r.id=t.record_id AND r.slug=%s AND t.locale=%s RETURNING t.record_id",(slug,locale)).fetchone()
        if not x:raise ValueError("Not found")
        audit(c,x["record_id"],locale,actor,"withdrawn")
def available(id):
    with db() as c:return [r["locale"] for r in c.execute("""SELECT t.locale FROM translations t JOIN records r ON r.id=t.record_id WHERE r.id=%s AND r.status='published' AND t.status='published' AND t.base_updated_at=r.updated_at ORDER BY t.locale""",(id,)).fetchall()]
def alternates(id,kind,slug):
    p="/"+kind+"/"+slug
    langs=available(id)
    if not langs:return "",""
    head='<link rel="alternate" hreflang="en" href="'+e(SITE+p)+'"><link rel="alternate" hreflang="x-default" href="'+e(SITE+p)+'">'+''.join('<link rel="alternate" hreflang="'+l+'" href="'+e(SITE+"/lang/"+l+p)+'">' for l in langs)
    links='<nav aria-label="Available languages"><a href="'+e(p)+'">English</a>'+''.join('<a href="'+e("/lang/"+l+p)+'">'+e(LOCALES[l])+'</a>' for l in langs)+'</nav>'
    return head,links
def editions(c):
    rows = c.execute("""SELECT t.locale,count(*) AS total FROM translations t JOIN records r ON r.id=t.record_id
                     WHERE r.status='published' AND t.status='published' AND t.base_updated_at=r.updated_at
                     GROUP BY t.locale ORDER BY t.locale""").fetchall()
    return {r["locale"]:r["total"] for r in rows if r["locale"] in LOCALES}


def get(h,p,a):
    if p == "/languages":
        with db() as c:
            counts = editions(c)
        body = '<h1>Languages</h1><p><a href="/">English library</a></p>'
        if counts:
            body += '<p>Available translations by language</p><div class="grid">'
            body += ''.join(f'<a class="tile" lang="{l}" dir="auto" href="/lang/{l}">{e(LOCALES[l])} ({n})</a>' for l,n in counts.items())+'</div>'
        else:
            body += '<p>No reviewed translations are available yet. <a href="/sourcing">Browse buying terms by market</a> in the English edition.</p>'
        h.reply(200,shell("Languages","Browse available translations of reviewed records.",p,body,not counts))
        return True
    if not p.startswith("/lang/"):return False
    parts=p.strip("/").split("/")
    if len(parts) not in (2,4) or parts[1] not in LOCALES or (len(parts)==4 and parts[2] not in SECTIONS):h.reply(404,"Not found","text/plain");return True
    l=parts[1]
    with db() as c:
        q="""SELECT r.id,r.kind,r.slug,r.source_url,r.source_title,t.title,t.summary,t.body,t.translator,t.reviewer,t.reviewed_at,t.updated_at FROM translations t JOIN records r ON r.id=t.record_id WHERE t.locale=%s AND t.status='published' AND r.status='published' AND t.base_updated_at=r.updated_at"""
        if len(parts)==2:
            rows=c.execute(q+" ORDER BY t.title LIMIT 100",(l,)).fetchall()
            body='<h1>'+e(LOCALES[l])+'</h1><div class="grid">'+''.join('<article class="tile"><h2><a href="/lang/'+l+'/'+e(r["kind"])+'/'+e(r["slug"])+'">'+e(r["title"])+'</a></h2><p>'+e(r["summary"])+'</p></article>' for r in rows)+'</div>'
            if not rows:body+='<p>No reviewed translations published yet. <a href="/">English edition</a></p>'
            out=shell(LOCALES[l],LOCALES[l],p,body,not rows)
        else:
            r=c.execute(q+" AND r.kind=%s AND r.slug=%s",(l,parts[2],parts[3])).fetchone()
            if not r:h.reply(404,"Not found","text/plain");return True
            head,links=alternates(r["id"],r["kind"],r["slug"])
            body=links+'<h1>'+e(r["title"])+'</h1><p>'+e(r["summary"])+'</p><div class="article-body">'+e(r["body"])+'</div><aside>Translation: '+e(r["translator"])+' · Review: '+e(r["reviewer"])+' · '+e(r["reviewed_at"])+'<br><a href="'+e(r["source_url"])+'">'+e(r["source_title"])+'</a></aside>'
            out=shell(r["title"],r["summary"],p,body,schema={"@context":"https://schema.org","@type":"WebPage","name":r["title"],"url":SITE+p,"inLanguage":l,"citation":r["source_url"]}).replace("</head>",head+"</head>")
    out=out.replace('<html lang="en">','<html lang="'+l+'" dir="'+("rtl" if l in RTL else "ltr")+'">').replace('<main>','<main lang="'+l+'">')
    h.reply(200,out);return True
def sitemap_paths(c,start,end):
    return ["/lang/"+r["locale"]+"/"+r["kind"]+"/"+r["slug"] for r in c.execute("""SELECT t.locale,r.kind,r.slug FROM translations t JOIN records r ON r.id=t.record_id WHERE r.status='published' AND t.status='published' AND t.base_updated_at=r.updated_at AND r.id BETWEEN %s AND %s ORDER BY r.id,t.locale""",(start,end)).fetchall()]
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("action",choices=["draft","publish","withdraw"]);p.add_argument("slug");p.add_argument("locale",choices=LOCALES);p.add_argument("--actor",required=True);p.add_argument("--file");a=p.parse_args()
    if a.action=="draft":
        if not a.file:p.error("--file required")
        save(a.slug,a.locale,json.loads(Path(a.file).read_text()),a.actor)
    elif a.action=="publish":publish(a.slug,a.locale,a.actor)
    else:withdraw(a.slug,a.locale,a.actor)

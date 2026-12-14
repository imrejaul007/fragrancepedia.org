"""Source-reviewed fragrance mixture discovery; no implied formula or safety certification."""
from server import db,e,shell,json_safe,SITE,cards
from record_ops import FIELDS
from urllib.parse import urlencode
def find(q="",application="",family="",country="",page=1):
    sql="""SELECT id,slug,kind,title,summary,country_code,source_url,source_title,evidence_status,reviewer,reviewed_at,updated_at,public_data FROM records WHERE status='published' AND kind='fragrances'"""
    params=[]
    if q:
        sql+=" AND to_tsvector('simple',title || ' ' || summary || ' ' || body) @@ plainto_tsquery('simple',%s)";params.append(q)
    if application:
        sql+=" AND EXISTS(SELECT 1 FROM regexp_split_to_table(lower(coalesce(public_data->>'applications','')), '[,;]') AS a(value) WHERE trim(value)=lower(%s))";params.append(application)
    if family:
        sql+=" AND lower(coalesce(public_data->>'fragrance_family',''))=lower(%s)";params.append(family)
    if country:
        sql+=" AND country_code=%s";params.append(country)
    sql+=" ORDER BY title,id LIMIT 25 OFFSET %s";params.append((page-1)*24)
    with db() as c: rows=c.execute(sql,params).fetchall()
    for r in rows:
        r["public_data"]={k:v for k,v in r["public_data"].items() if k in FIELDS}
        r["url"]=SITE+"/fragrances/"+r["slug"]
    return rows
def get(h,p,a):
    if p not in ("/catalogue","/api/v1/fragrances"):return False
    vals={k:a.get(k,[""])[0][:150].strip() for k in ("q","application","family","country")}
    vals["country"]=vals["country"].upper()
    try:page=max(1,min(500,int(a.get("page",["1"])[0])))
    except ValueError:page=1
    rows=find(**vals,page=page)
    if p.startswith("/api/"):
        h.reply(200,json_safe({"records":rows[:24],"page":page,"has_more":len(rows)>24,"limitations":"Source-reviewed profiles, not verified stock, formula disclosure, IFRA certification or endorsement."}),"application/json");return True
    body='<h1>Fragrance oil catalogue</h1><p>Search documented commercial fragrance mixtures and profiles. Notes are descriptive, not ingredient declarations. Suitability and stock must be confirmed for the exact product.</p><form class="filter" method="get">'+''.join('<label>'+e(k.title())+'<input name="'+k+'" value="'+e(v)+'"></label>' for k,v in vals.items())+'<button>Search</button></form><div class="grid">'+cards(rows[:24])+'</div>'
    query={k:v for k,v in vals.items() if v}
    for n,label in ((page-1,"Previous"),(page+1,"Next")):
        if (n<page and n>0) or (n>page and len(rows)>24):body+='<a href="?'+e(urlencode(dict(query,page=n)))+'">'+label+'</a> '
    canonical=p+("?" + urlencode(dict(query,**({"page":page} if page>1 else {}))) if query or page>1 else "")
    if page>1 and not rows:h.reply(404,"No more records","text/plain");return True
    h.reply(200,shell("Fragrance oil catalogue","Reviewed commercial fragrance profiles",canonical,body,not rows or bool(query),crumbs=[("Home","/"),("Fragrance catalogue",p)]));return True

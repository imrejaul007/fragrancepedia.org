"""Original practical reference guides. Editorial checklists, not independently tested research."""
from server import e,shell,json_safe,SITE
from reference_data import GUIDE_DATA
def search(q=""):
    terms=q.casefold().split()
    return [{"slug":k,"title":v["title"],"answer":v["answer"],"url":SITE+"/guides/"+k,"sources":v["sources"],"status":"educational editorial guide; not independent laboratory research"} for k,v in GUIDE_DATA.items() if all(t in (v["title"]+" "+v["answer"]+" "+" ".join(a+" "+b for a,b in v["sections"])).casefold() for t in terms)]
def get(h,p,a):
    if p=="/api/v1/guides":
        q=a.get("q",[""])[0][:150]
        h.reply(200,json_safe({"guides":search(q)}),"application/json");return True
    if p=="/guides":
        body='<h1>Fragrance oil reference library</h1><p>Practical sourcing and documentation checklists, with primary references. Educational editorial guidance, not independently tested product claims.</p><div class="grid">'+''.join('<article class="tile"><h2><a href="/guides/'+k+'">'+e(v["title"])+'</a></h2><p>'+e(v["answer"])+'</p></article>' for k,v in GUIDE_DATA.items())+'</div>'
        h.reply(200,shell("Fragrance oil reference guides","Practical fragrance oil sourcing and documentation guidance",p,body,crumbs=[("Home","/"),("Reference guides",p)]));return True
    if not p.startswith(("/guides/","/api/v1/guide/")):return False
    slug=p.split("/")[-1];v=GUIDE_DATA.get(slug)
    if not v:h.reply(404,"Guide not found","text/plain");return True
    canonical="/guides/"+slug
    if p.startswith("/api/"):
        h.reply(200,json_safe(dict(v,url=SITE+canonical,status="educational editorial guide; not independently tested")),"application/json");return True
    body='<article class="reference-body"><span class="eyebrow">Educational reference · Editorial guidance</span><h1>'+e(v["title"])+'</h1><p class="answer"><strong>'+e(v["answer"])+'</strong></p>'+''.join('<h2>'+e(t)+'</h2><p>'+e(d)+'</p>' for t,d in v["sections"])+'<aside><strong>Scope:</strong> This is a practical editorial guide, not a laboratory finding, regulatory determination or supplier endorsement. Qualified review is required for product-specific decisions.</aside><h2>Primary references</h2><ul>'+''.join('<li><a href="'+e(u)+'">'+e(t)+'</a></li>' for t,u in v["sources"])+'</ul><h2>Related resources</h2><ul>'+''.join('<li><a href="/guides/'+k+'">'+e(GUIDE_DATA[k]["title"])+'</a></li>' for k in v["related"] if k in GUIDE_DATA)+'</ul><p><a href="/materials">Aroma compound reference</a> · <a href="/suppliers">Supplier directory</a> · <a href="/calculators">Calculators</a> · <a href="/editorial">Editorial policy</a></p></article>'
    h.reply(200,shell(v["title"],v["answer"],p,body,schema={"@type":"WebPage","name":v["title"],"citation":[u for t,u in v["sources"]]},crumbs=[("Home","/"),("Reference guides","/guides"),(v["title"],p)]));return True

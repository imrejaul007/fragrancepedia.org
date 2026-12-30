"""Original practical reference guides. Editorial checklists, not independently tested research."""
from server import e,shell,json_safe,SITE
from reference_data import GUIDE_DATA
TOPICS = {
    "candle-trial": ["fragrance oil for candles", "candle fragrance", "candle wax"],
    "fine-fragrance-oil-trials": ["how to make perfume", "perfume making"],
    "oud-and-agarwood": ["oud", "agarwood", "oud oil", "agarwood oil"],
    "white-musk": ["white musk", "musk oil"],
    "fragrance-oil-vs-essential-oil": ["difference between fragrance oil and essential oil"],
    "ifra-certificate": ["IFRA certificate", "read an IFRA certificate"],
    "what-is-ifra": ["IFRA"],
    "buy-fragrance-oils-wholesale": ["wholesale fragrance oil", "fragrance oil suppliers"],
}


def guide_score(q, slug, guide):
    from knowledge import score, tokens
    text = " ".join(a+" "+b for a,b in guide["sections"])
    terms = tokens(q)
    if not terms:
        return 0
    if any(tokens(alias)==terms for alias in TOPICS.get(slug, [])):
        return 7
    base = score(q,guide["title"],[],guide["answer"])
    if terms <= tokens(text+" "+guide["title"]+" "+guide["answer"]):
        base = max(base, 1 + len(terms & tokens(guide["title"]))/len(terms))
    return base


def search(q=""):
    matches = [(guide_score(q,k,v) if q.strip() else 1,k,v) for k,v in GUIDE_DATA.items()]
    return [{"slug":k,"title":v["title"],"answer":v["answer"],"url":SITE+"/guides/"+k,
             "sources":v["sources"],"status":"educational editorial guide; not independent laboratory research"}
            for rank,k,v in sorted(matches,key=lambda match:-match[0]) if rank]


def get(h,p,a):
    if p=="/api/v1/guides":
        q=a.get("q",[""])[0][:150]
        h.reply(200,json_safe({"guides":search(q)}),"application/json");return True
    if p=="/guides":
        from ui import guide_index
        body=guide_index(GUIDE_DATA)
        h.reply(200,shell("Fragrance oil reference guides","Practical fragrance oil sourcing and documentation guidance",p,body,crumbs=[("Home","/"),("Reference guides",p)]));return True
    if not p.startswith(("/guides/","/api/v1/guide/")):return False
    slug=p.split("/",4)[-1] if p.startswith("/api/") else p[len("/guides/"):]
    v=GUIDE_DATA.get(slug)
    if not v:h.reply(404,"Guide not found","text/plain");return True
    canonical="/guides/"+slug
    if p.startswith("/api/"):
        h.reply(200,json_safe(dict(v,url=SITE+canonical,status="educational editorial guide; not independently tested")),"application/json");return True
    links = ''.join(f'<a href="#part-{i}">{e(t)}</a>' for i,(t,_) in enumerate(v["sections"],1))
    sections = ''.join(f'<h2 id="part-{i}">{e(t)}</h2><p>{e(d)}</p>' for i,(t,d) in enumerate(v["sections"],1))
    tool = {"candle-trial":"wax-load","fragrance-load":"finished-load","price-per-kg":"unit-price"}.get(slug)
    action = f'<a href="/calculators/{tool}">Open calculator</a>' if tool else ''
    body = f"""<article class="reference-body"><span class="eyebrow">Educational reference · Editorial guidance</span>
    <h1>{e(v['title'])}</h1><p class="answer"><strong>{e(v['answer'])}</strong></p>
    <nav class="chapter" aria-label="On this page"><a href="#references">Primary references</a>
    {action}<a href="/api/v1/guide/{slug}">Guide data (JSON)</a></nav>
    <details class="chapter-list"><summary>On this page</summary>{links}<a href="#related">Related resources</a></details>
    {sections}"""+'<aside><strong>Scope:</strong> This is a practical editorial guide, not a laboratory finding, regulatory determination or supplier endorsement. Qualified review is required for product-specific decisions.</aside><h2 id="references">Primary references</h2><ul>'+''.join('<li><a href="'+e(u)+'">'+e(t)+'</a></li>' for t,u in v["sources"])+'</ul><h2 id="related">Related resources</h2><ul>'+''.join('<li><a href="/guides/'+k+'">'+e(GUIDE_DATA[k]["title"])+'</a></li>' for k in v["related"] if k in GUIDE_DATA)+'</ul><p><a href="/materials">Aroma compound reference</a> · <a href="/sourcing">Country sourcing guides</a> · <a href="/guides/buyer-rfq">Quotation checklist</a> · <a href="/calculators">Calculators</a> · <a href="/editorial">Editorial policy</a></p></article>'
    h.reply(200,shell(v["title"],v["answer"],p,body,schema={"@type":"WebPage","name":v["title"],"citation":[u for t,u in v["sources"]]},crumbs=[("Home","/"),("Reference guides","/guides"),(v["title"],p)]));return True

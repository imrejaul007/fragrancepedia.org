"""Country sourcing research guides; separate from reviewed supplier records."""
import json
from pathlib import Path
DATA = json.loads((Path(__file__).resolve().parent / "data" / "country-search-intent.json").read_text(encoding="utf-8"))
COUNTRIES = {r["code"]: r for r in DATA["countries"]}
ROOT = "/sourcing"
def sitemap_paths():
    from trade_reading import PATH
    return [ROOT, PATH] + [ROOT + "/" + code for code in sorted(COUNTRIES)]
def matching_country(query):
    import re
    q = " ".join(query.casefold().split())
    if not q:
        return None
    aliases = {"uae":"ae","dubai":"ae","abu dhabi":"ae","uk":"gb","usa":"us","turkey":"tr",
               "brasil":"br","italia":"it","españa":"es","polska":"pl","日本":"jp","nederland":"nl",
               "deutschland":"de","méxico":"mx","türkiye":"tr"}
    names = {r["country"].casefold(): k for k, r in COUNTRIES.items()}
    for name, code in {**names, **aliases}.items():
        if re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", q):
            return code
    return next((k for k, r in COUNTRIES.items() if q in [s.casefold() for s in r["queries"]]), None)


def sample_inquiry(r):
    from html import escape
    item = r.get("inquiry")
    if not item:
        return ""
    return ('<h3>Example message for a supplier</h3><blockquote lang="' +
            escape(item["lang"]) + '" dir="auto">' + escape(item["phrase"]) + '</blockquote>')


def get(h,p,a):
    from server import e,shell,json_safe,SITE
    from trade_reading import PATH, page
    if p == PATH:
        h.reply(200, page())
        return True
    if p == "/api/v1/sourcing":
        code = a.get("country",[""])[0].lower()
        if code and code not in COUNTRIES:
            h.reply(404,json_safe({"error":"Country guide not found"}),"application/json");return True
        result = [COUNTRIES[code]] if code else list(COUNTRIES.values())
        h.reply(200,json_safe({"as_of":DATA["as_of"],"method":DATA["method"],"countries":[dict(r,url=SITE+ROOT+"/"+r["code"]) for r in result]}),"application/json");return True
    if p == ROOT:
        query = a.get("q",[""])[0][:100].strip().casefold()
        selected = matching_country(query)
        matches = {k:r for k,r in COUNTRIES.items() if not query or k == selected or query in (r["country"]+" "+k+" "+" ".join(r["queries"])).casefold()}
        tiles = "".join('<article class="tile"><h2><a href="'+ROOT+'/'+e(code)+'">'+e(r["country"])+'</a></h2><p>'+e(r["queries"][0])+'</p><p>'+e(r["advice"])+'</p></article>' for code,r in sorted(matches.items(),key=lambda x:x[1]["country"]))
        body = '<h1>Where to source fragrance oils by country</h1><p>Choose a market to learn its trade terminology, prepare supplier inquiries and compare purchasing conditions. These are editorial research guides, not verified supplier rankings.</p><form method="get" action="/sourcing"><label>Find a country or search term <input name="q" maxlength="100" value="'+e(query)+'"></label><button>Search</button></form><div class="grid">'+(tiles or "<p>No matching country guide yet.</p>")+'</div><p><a href="/country-directory">Reviewed country directory</a> · <a href="/reading-trade-data">Compare import values in five markets</a> · <a href="/api/v1/sourcing">Machine-readable research</a></p>'
        h.reply(200,shell("Fragrance oil sourcing by country","Country-specific wholesale fragrance oil buying guidance, search terminology and supplier inquiry checklists.",p,body,noindex=bool(query),crumbs=[("Home","/"),("Sourcing",p)]));return True
    if not p.startswith(ROOT+"/"):return False
    code = p[len(ROOT)+1:]
    r = COUNTRIES.get(code)
    if not r:
        h.reply(404,"Country sourcing guide not found","text/plain");return True
    title = "Wholesale fragrance oil sourcing in " + r["country"]
    terms = "".join('<li><span lang="'+e(r["language"])+'" dir="auto">'+e(q)+'</span></li>' if r["language"]!="ar" or any("\\u0600"<=ch<="\\u06ff" for ch in q) else '<li>'+e(q)+'</li>' for q in r["queries"])
    # Each phrase is a search suggestion, not a demand measurement.
    body = '<article class="reference-body"><span class="eyebrow">Country sourcing research · '+e(DATA["as_of"])+'</span><h1>'+e(title)+'</h1><p class="answer"><strong>'+e(r["advice"])+'</strong></p><h2>What to search for</h2><ul>'+terms+'</ul><h2>What to ask a supplier</h2><p>'+e(r["question"])+'</p>'+sample_inquiry(r)+'<p>Provide intended application, desired scent profile, sample quantity, repeat-order quantity and destination. Ask for MOQ, manufacturing and dispatch locations, lead time, batch identification, applicable SDS and IFRA documentation, and written freight terms. A concentrate is not necessarily safe to use directly on skin.</p><h2>How to compare quotes</h2><p>Request prices in '+e(r["currency"])+' or a clearly identified alternative currency. Normalize quantity by mass, compare duties, taxes and freight separately, and test the same formulation before committing to a bulk order. No live price or local stock is implied here.</p><h2>Find suppliers and technical guidance</h2><p><a href="/guides/supplier-verification">Evaluate a supplier</a> · <a href="/country-directory">Country directory</a> · <a href="/reading-trade-data">Read trade figures</a> · <a href="/guides">Reference guides</a> · <a href="/calculators">Calculators</a></p><h2>Research evidence and limitations</h2><p><a href="'+e(r["source"])+'">'+e(r["source_title"])+'</a> illustrates market terminology, not an independently verified supplier recommendation. '+e(DATA["method"])+'</p><p><a href="/editorial">Editorial policy</a> · <a href="/transparency">Disclosure</a> · <a href="/sourcing">All country guides</a></p></article>'
    h.reply(200,shell(title,r["advice"],p,body,schema={"@type":"WebPage","name":title,"citation":[r["source"]]},crumbs=[("Home","/"),("Sourcing",ROOT),(r["country"],p)]));return True

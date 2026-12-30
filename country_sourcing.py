"""Country sourcing research guides; separate from reviewed supplier records."""
import json
from pathlib import Path
DATA = json.loads((Path(__file__).resolve().parent / "data" / "country-search-intent.json").read_text(encoding="utf-8"))
COUNTRIES = {r["code"]: r for r in DATA["countries"]}
ROOT = "/sourcing"
def sitemap_paths():
    from trade_reading import PATH
    return [ROOT, PATH, "/buyer-listing"] + [ROOT + "/" + code for code in sorted(COUNTRIES)]
def matching_country(query):
    import re
    q = " ".join(query.casefold().split())
    if not q:
        return None
    aliases = {"uae":"ae","dubai":"ae","abu dhabi":"ae","uk":"gb","usa":"us","turkey":"tr",
               "brasil":"br","italia":"it","españa":"es","polska":"pl","日本":"jp","nederland":"nl",
               "deutschland":"de","méxico":"mx","türkiye":"tr","czech republic":"cz","korea":"kr","中国":"cn","한국":"kr","россия":"ru","مصر":"eg","schweiz":"ch","suisse":"ch","česko":"cz","belgique":"be","belgië":"be","ไทย":"th"}
    names = {r["country"].casefold(): k for k, r in COUNTRIES.items()}
    exact = [k for k,r in COUNTRIES.items() if q in [s.casefold() for s in r["queries"]]]
    if len(exact)==1:
        return exact[0]
    matches={code for name,code in {**names,**aliases}.items()
             if re.search(r"(?<!\w)"+re.escape(name)+r"(?!\w)",q)}
    return next(iter(matches)) if len(matches)==1 else None


def directory_suggestion(query, code, lookup, render):
    """Separate location suggestions from literal record matches."""
    import re
    from html import escape
    if code not in COUNTRIES or re.search(r"\b(?:buyers?|importers?|customers?)\b", query, re.I):
        return ""
    roles = {
        "suppliers": r"\b(?:suppliers?|wholesalers?|distributors?|vendors?)\b",
        "manufacturers": r"\b(?:manufacturers?|fragrance houses?)\b",
    }
    matches = [kind for kind, pattern in roles.items() if re.search(pattern, query, re.I)]
    if len(matches) != 1:
        return ""
    kind = matches[0]
    rows = lookup(kind, "", code.upper(), 1)
    if not rows:
        return ""
    location = escape(COUNTRIES[code]["country"])
    return ('<section><h2>Related '+kind+' in '+location+'</h2>'
            '<p>These profiles match the business location only. Check the product, wholesale terms and dispatch address with the seller.</p>'
            '<div class="grid">'+render(rows[:4])+'</div>'
            '<p><a href="/'+kind+'?country='+code.upper()+'">Browse '+kind+' in '+location+'</a></p></section>')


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
    if p == "/buyer-listing":
        title = "How to authorize a public buyer listing"
        description = "Decide which business details may appear in the buyer directory and how to request a correction or withdrawal."
        body = """<article class="reference-body"><h1>How to authorize a public buyer listing</h1>
        <p>Only an authorized representative may opt a business into the <a href="/buyers">buyer directory</a>. A previous order, trade record or request for a quote does not grant permission.</p>
        <h2>1. Prepare the public entry</h2>
        <p>Write a short purchasing description. Include the business name, country, product categories, intended application and an official public business page. Leave out personal names, direct phone numbers, identification documents, invoice numbers and private correspondence.</p>
        <h2>2. Review the exact wording</h2>
        <p>Public entries can be indexed by search engines and reused through the public API. Keep a dated copy of the exact text and this authorization in your private records.</p>
        <blockquote>I am authorized to represent [business]. I approve publication of the attached text dated [date] on Fragrancepedia and in its public data feeds. I understand that others may retain copies. This permission covers this version only.</blockquote>
        <p>Keep the representative’s name, role, decision date and evidence of authority separate from the public text. A reviewer must check the evidence and scope before publication. This page does not collect submissions.</p>
        <h2>3. Correct or withdraw a listing</h2>
        <p>Use the <a href="/corrections">correction channel</a> to identify the public page and its FP number and request a correction or removal. Do not post proof of identity or private contact information in a public issue. Removal from this directory cannot erase copies held by others.</p>
        <p><a href="/privacy">Privacy</a> · <a href="/editorial">Editorial policy</a> · <a href="/guides/buyer-rfq">Prepare a quotation request</a></p></article>"""
        h.reply(200, shell(title, description, p, body, crumbs=[("Home","/"),("Buyer consent",p)]))
        return True
    if p == PATH:
        h.reply(200, page())
        return True
    if p == "/api/v1/sourcing":
        code = a.get("country",[""])[0].lower()
        if code and code not in COUNTRIES:
            h.reply(404,json_safe({"error":"Country guide not found"}),"application/json");return True
        result = [COUNTRIES[code]] if code else list(COUNTRIES.values())
        h.reply(200,json_safe({"as_of":max(r.get("as_of",DATA["as_of"]) for r in result),"method":DATA["method"],"countries":[dict(r,as_of=r.get("as_of",DATA["as_of"]),url=SITE+ROOT+"/"+r["code"]) for r in result]}),"application/json");return True
    if p == ROOT:
        query = a.get("q",[""])[0][:100].strip().casefold()
        selected = matching_country(query)
        matches = {k:r for k,r in COUNTRIES.items() if not query or k == selected or query in (r["country"]+" "+k+" "+" ".join(r["queries"])).casefold()}
        tiles = "".join('<article class="tile"><h2><a href="'+ROOT+'/'+e(code)+'">'+e(r["country"])+'</a></h2><p>'+e(r["queries"][0])+'</p><p>'+e(r["advice"])+'</p></article>' for code,r in sorted(matches.items(),key=lambda x:x[1]["country"]))
        body = '<h1>Where to source fragrance oils by country</h1><p>Choose a market to learn its trade terminology, prepare supplier inquiries and compare purchasing conditions. For individual businesses, see the <a href="/suppliers">supplier directory</a> and <a href="/manufacturers">manufacturer profiles</a>. A country guide does not imply local stock or endorsement.</p><form method="get" action="/sourcing"><label>Find a country or search term <input name="q" maxlength="100" value="'+e(query)+'"></label><button>Search</button></form><div class="grid">'+(tiles or "<p>No matching country guide yet.</p>")+'</div><p><a href="/country-directory">Reviewed country directory</a> · <a href="/reading-trade-data">Compare import values in five markets</a> · <a href="/api/v1/sourcing">Machine-readable research</a></p>'
        h.reply(200,shell("Fragrance oil sourcing by country","Country-specific wholesale fragrance oil buying guidance, search terminology and supplier inquiry checklists.",p,body,noindex=bool(query),crumbs=[("Home","/"),("Sourcing",p)]));return True
    if not p.startswith(ROOT+"/"):return False
    code = p[len(ROOT)+1:]
    r = COUNTRIES.get(code)
    if not r:
        h.reply(404,"Country sourcing guide not found","text/plain");return True
    title = "Wholesale fragrance oil sourcing in " + r["country"]
    terms = "".join('<li><span lang="'+e(r["language"])+'" dir="auto">'+e(q)+'</span></li>' if r["language"]!="ar" or any("\\u0600"<=ch<="\\u06ff" for ch in q) else '<li>'+e(q)+'</li>' for q in r["queries"])
    # Each phrase is a search suggestion, not a demand measurement.
    body = '<article class="reference-body"><span class="eyebrow">Country sourcing research · '+e(r.get("as_of",DATA["as_of"]))+'</span><h1>'+e(title)+'</h1><p class="answer"><strong>'+e(r["advice"])+'</strong></p><h2>What to search for</h2><ul>'+terms+'</ul><h2>What to ask a supplier</h2><p>'+e(r["question"])+'</p>'+sample_inquiry(r)+'<p>Provide intended application, desired scent profile, sample quantity, repeat-order quantity and destination. Ask for MOQ, manufacturing and dispatch locations, lead time, batch identification, applicable SDS and IFRA documentation, and written freight terms. A concentrate is not necessarily safe to use directly on skin.</p><h2>How to compare quotes</h2><p>Request prices in '+e(r["currency"])+' or a clearly identified alternative currency. Normalize quantity by mass, compare duties, taxes and freight separately, and test the same formulation before committing to a bulk order. No live price or local stock is implied here.</p><h2>Find suppliers and technical guidance</h2><p><a href="/guides/supplier-verification">Evaluate a supplier</a> · <a href="/country-directory">Country directory</a> · <a href="/reading-trade-data">Read trade figures</a> · <a href="/guides">Reference guides</a> · <a href="/calculators">Calculators</a></p><h2>Research evidence and limitations</h2><p><a href="'+e(r["source"])+'">'+e(r["source_title"])+'</a> illustrates market terminology, not an independently verified supplier recommendation. '+e(DATA["method"])+'</p><p><a href="/editorial">Editorial policy</a> · <a href="/transparency">Disclosure</a> · <a href="/sourcing">All country guides</a></p></article>'
    h.reply(200,shell(title,r["advice"],p,body,schema={"@type":"WebPage","name":title,"citation":[r["source"]],"dateModified":r.get("as_of",DATA["as_of"])},crumbs=[("Home","/"),("Sourcing",ROOT),(r["country"],p)]));return True

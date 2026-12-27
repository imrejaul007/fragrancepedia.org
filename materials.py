"""Public chemical identity references, kept separate from supplier and batch claims."""
import re
import unicodedata
from urllib.parse import urlencode

from server import SITE, e, json_safe, shell

from compound_data import ROWS
from material_index import expand, CLASSES, WEIGHTS_URL
from collections import Counter
from identity_check import label

TITLE = "Aroma compound reference"
INTRO = "Look up a compound by name, CAS number, molecular formula or InChIKey. Compare identities across labels, quotations and technical documents."
SCOPE = "These entries describe individual compounds. Confirm the composition, purity and suitability of a commercial product with its supplier."
DATA = {}
for name, cas, formula, inchikey, family, first, second, note, related in ROWS:
    slug = name.lower().replace(" ", "-")
    DATA[slug] = dict(slug=slug, name=name, cas=cas, inchikey=inchikey, formula=formula, chemical_class=family,
                      aliases=[first, second], note=note, compare_with=related,
                      url=SITE + "/materials/" + slug, source="NIST Chemistry WebBook, SRD 69",
                      source_url="https://webbook.nist.gov/cgi/cbook.cgi?ID=" + cas)


DATA = expand(DATA, SITE)
FAMILIES = Counter(r['chemical_class'] for r in DATA.values())
PAGE_SIZE = 24

def normalize(value):
    return " ".join(re.findall(r"\w+", unicodedata.normalize("NFKC", value).casefold()))


INDEX = {r["slug"]:(set(normalize(n) for n in [r["name"], *r["aliases"]]),
                     set(normalize(" ".join([r["name"], *r["aliases"], r["slug"], r["formula"], r["chemical_class"]])).split()))
         for r in DATA.values()}

EXACT_NAMES = {label(r["name"]): r for r in DATA.values()}
EXACT_CAS = {r["cas"]:r for r in DATA.values()}
BY_LABEL = {}
for record in DATA.values():
    for key in {label(n) for n in [record["name"], *record["aliases"]]}:
        BY_LABEL.setdefault(key, []).append(record)


def question_subject(text):
    # Only strip question syntax, retaining stereochemistry and locants.
    subject = text.strip().rstrip("?").strip()
    subject = re.sub(r"^(?:what(?: is|['’]s)|define|tell me about|look up)\s+", "", subject, flags=re.I)
    subject = re.sub(r"^(?:the\s+)?(?:CAS(?: registry)?(?: number| rn)?|molecular formula|inchikey)\s+(?:for|of)\s+", "", subject, flags=re.I)
    subject = re.sub(r"\s+(?:CAS (?:number|RN)|molecular formula|inchikey)$","",subject,flags=re.I)
    return subject.strip()


def search(query=""):
    if not query.strip():
        return list(DATA.values())
    query = question_subject(query)
    if not query:
        return []
    if any(mark in query for mark in ("(+)", "(-)", "(−)", "(±)")):
        return [r for r in DATA.values() if label(query) in {label(n) for n in [r["name"],*r["aliases"]]}]
    key = re.sub(r"^INCHIKEY\s*[:=]?\s*", "", query.strip().upper())
    if re.fullmatch("[A-Z]{14}-[A-Z]{10}-[A-Z]", key):
        return [row for row in DATA.values() if row["inchikey"] == key]
    terms = normalize(query).split()
    if query.strip() and not terms:
        return []
    if terms and terms[0] == "cas":
        terms = terms[1:]
        if terms and terms[0] in ("number","rn"):
            terms = terms[1:]
        if not terms:
            return []
    if terms and all(t.isdigit() for t in terms):
        from identity_check import parse_cas
        number, error = parse_cas(query)
        if error:
            return []
        return [row for row in DATA.values() if number == row["cas"]]
    matches = []
    normalized = normalize(query)
    for row in DATA.values():
        names,tokens=INDEX[row["slug"]]
        if normalized in names or all(any(word == term or (term.isalpha() and word.startswith(term))
                                           for word in tokens) for term in terms):
            matches.append((0 if label(query)==label(row["name"]) else 1 if normalized in names else 2,row))
    return [row for _, row in sorted(matches, key=lambda item: item[0])]


def source_link(r):
    return f'<a href="{e(r["source_url"])}">{e(r["source"])} · {e(r["cas"])}</a>'


def link(r):
    return f'<a href="/materials/{r["slug"]}">{e(r["name"])}</a>'


def compare_url(a, b):
    return "/materials/compare?" + urlencode({"first": a, "second": b})


def cards(rows):
    return '<div class="grid substances">' + ''.join(
        f'<article class="tile"><span class="eyebrow">{r["chemical_class"]}</span>'
        f'<h2>{link(r)}</h2><p>CAS {r["cas"]} · {r["formula"]}</p>'
        f'<p>{r["molar_mass_g_mol"]:.3f} g/mol</p></article>' for r in rows) + '</div>'


def selector(field, label, chosen):
    options = ''.join(f'<option value="{key}"{" selected" if key == chosen else ""}>{e(r["name"])}</option>'
                      for key, r in DATA.items())
    return f'<label>{label}<select name="{field}">{options}</select></label>'


def compare_form(first="geraniol", second="nerol"):
    return ('<form class="filter pair" action="/materials/compare">' +
            selector("first", "First compound", first) + selector("second", "Second compound", second) +
            '<button>Compare</button></form>')


def compare(h, args):
    keys = [args.get(k, [default])[0] for k, default in (("first", "geraniol"), ("second", "nerol"))]
    form = compare_form(*keys)
    crumbs = [("Home", "/"), (TITLE, "/materials"), ("Compare", "/materials/compare")]
    if keys[0] == keys[1] or any(k not in DATA for k in keys):
        h.reply(400, shell("Choose two compounds", INTRO, "/materials/compare",
                           "<h1>Choose two different compounds from the list</h1>" + form, True, crumbs=crumbs))
        return
    a, b = (DATA[k] for k in keys)
    heading = a["name"] + " vs " + b["name"]
    summary = (f'Both compounds have the formula {a["formula"]}. Compare their CAS numbers to tell them apart.'
               if a["formula"] == b["formula"] else
               f'{a["name"]} has the formula {a["formula"]}. {b["name"]} has the formula {b["formula"]}.')
    body = f'<h1>{e(heading)}</h1><p>{e(summary)}</p>{form}<div class="grid compare">'
    for r in (a, b):
        body += f'<article class="tile"><h2>{link(r)}</h2>{facts(r)}<p>{e(r["note"])}</p>{source_link(r)}</article>'
    body += f'</div><aside>{SCOPE}</aside>'
    h.reply(200, shell(heading, summary, "/materials/compare", body, True, crumbs=crumbs))


def facts(r):
    return ('<dl><dt>CAS number</dt><dd>' + r["cas"] + '</dd><dt>Molecular formula</dt><dd>' +
            r["formula"] + '</dd><dt>Chemical class</dt><dd>' + r["chemical_class"] +
            f'</dd><dt>Calculated molar mass</dt><dd>{r["molar_mass_g_mol"]:.3f} g/mol</dd>'
            '<dt>Standard InChIKey</dt><dd>' + r["inchikey"] + '</dd>' +
            ('<dt>Also listed as</dt><dd>' + ' · '.join(map(e, r["aliases"])) + '</dd>' if r["aliases"] else '') + '</dl>')


def evidence(row):
    html = '<h2>Identity source</h2><p>' + source_link(row) + '</p>'
    if row.get('survey_url'):
        html += (f'<p>CAS {row["cas"]} appears in the <a href="{e(row["survey_url"])}">'
                 f'2016 IFRA Transparency List, page {row["survey_page"]}</a>, covering reported use in 2015. '
                 'This third-party archive does not establish current use, approval or a safe concentration. '
                 '<a href="https://ifrafragrance.org/transparency-list">See the publisher’s current inventory and scope</a>.</p>')
    atoms = " + ".join(f"{n} × {k}" for k,n in row['atoms'].items())
    return html + (f'<p>We calculated the molar mass from {atoms} using '
                   f'<a href="{WEIGHTS_URL}">CIAAW abridged atomic weights</a>. '
                   'The value applies to the formula shown, excluding any carrier.</p>')


def profile(h, path, r):
    name = r["name"]
    desc = f'{name} is listed under CAS {r["cas"]} with the molecular formula {r["formula"]}.'
    from publication import EXAMPLES
    alternative, case = EXAMPLES.get(r["slug"],(r["compare_with"],""))
    other = DATA[alternative]
    example = (f'<h2>Check a supplier label</h2><p>{e(case)}</p>'
               f'<p>{e(name)} · {r["cas"]} / {link(other)} · {other["cas"]}</p>'
               f'<p><a href="{e(other["source_url"])}">Check the second identity in NIST</a></p>') if case else ""
    checker = "/materials/check?" + urlencode({"name":name,"cas":r["cas"]})
    related = [other] + [s for s in DATA.values() if s not in (r,other) and s["formula"] == r["formula"]]
    family = r['chemical_class']
    context = CLASSES.get(family,"")
    body = (f'<article class="reference-body"><span class="eyebrow">Compound identity</span>'
            f'<h1>{e(name)}</h1><p class="answer">{e(desc)}</p>{facts(r)}'
            f'<p><a href="{e(checker)}">Check this name and CAS number</a> · '
            f'<a href="{REFERENCE_ROOT}{e(r["inchikey"])}">Versioned identity record (JSON)</a></p>'
            f'<h2>How to distinguish it</h2><p>{e(r["note"])}</p>'
            f'<p><a href="{e(compare_url(r["slug"],other["slug"]))}">Compare {e(name)} and {e(other["name"])}</a></p>'
            f'{example}<p>{e(context)}</p>{evidence(r)}<aside>{SCOPE}</aside>'
            '<p><a href="/guides/ingredient-identity">Check an ingredient specification</a> · '
            '<a href="/guides/fragrance-oil-documents">Request supplier documents</a></p></article>'
            '<h2 class="section-title">Related compounds</h2>' + cards(related[:8]) +
            f'<div class="actions"><a href="/materials?{urlencode({"q":r["formula"]})}">Look up {e(r["formula"])}</a>'
            f'<a href="/materials?{urlencode({"family":family})}">Browse the {e(family.lower())} group</a></div>')
    schema = {"@type":"MolecularEntity","name":name,"alternateName":r["aliases"],
              "identifier":{"@type":"PropertyValue","propertyID":"CAS RN","value":r["cas"]},
              "inChIKey":r["inchikey"],"molecularWeight":str(r["molar_mass_g_mol"])+" g/mol","molecularFormula":r["formula"],"sameAs":r["source_url"],"description":desc}
    schema["citation"] = [r["source_url"], WEIGHTS_URL]
    if case:
        schema["citation"].append(other["source_url"])
    if r.get("survey_url"):
        schema["citation"].extend([r["survey_url"],"https://ifrafragrance.org/transparency-list"])
    h.reply(200, shell(f'{name} · CAS {r["cas"]} and molecular formula', desc, path, body, schema=schema,
                       crumbs=[("Home", "/"), (TITLE, "/materials"), (name, path)]))


REFERENCE_ROOT = "/api/v2/identities/"
BY_STRUCTURE = {r["inchikey"]: r for r in DATA.values()}


def reference_record(row):
    """Stable across slug changes. Revision describes exported fields only."""
    from hashlib import sha256
    import json
    record = {k: row[k] for k in ("name", "cas", "inchikey", "formula", "aliases",
                                   "chemical_class", "url", "source_url")}
    record.update(schema_version=1, scope=SCOPE, reference_url=SITE + REFERENCE_ROOT + row["inchikey"])
    payload = json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    record["revision"] = sha256(payload.encode("utf-8")).hexdigest()
    return record


def get(h, path, args):
    if path.startswith(REFERENCE_ROOT):
        row = BY_STRUCTURE.get(path[len(REFERENCE_ROOT):])
        if args:
            h.reply(400, json_safe({"error":"No query parameters accepted"}), "application/json")
        elif row is None:
            h.reply(404, json_safe({"error":"Unknown structure key"}), "application/json")
        else:
            h.reply(200, json_safe(reference_record(row)), "application/json")
        return True
    if path == "/api/v2/materials":
        page = args.get("page", ["1"])[0]
        family = args.get("family", [""])[0]
        if (set(args)-{"q","page","family"} or any(len(v)!=1 for v in args.values())
                or not re.fullmatch("[1-9][0-9]{0,3}",page) or (family and family not in FAMILIES)):
            h.reply(400,json_safe({"error":"Use a positive page, optional q and a known family"}),"application/json")
            return True
        rows = [r for r in search(args.get("q",[""])[0][:150]) if not family or r["chemical_class"]==family]
        start = (int(page)-1)*PAGE_SIZE
        fields = ("slug","name","cas","formula","inchikey","chemical_class","url","source_url")
        results = [{k:r[k] for k in fields} for r in rows[start:start+PAGE_SIZE]]
        h.reply(200,json_safe(dict(materials=results,count=len(rows),page=int(page),page_size=PAGE_SIZE,
                                   has_more=start+PAGE_SIZE<len(rows),scope=SCOPE)),"application/json")
        return True
    api = path.startswith("/api/v1/")
    root = "/api/v1/materials" if api else "/materials"
    if path != root and not path.startswith(root + "/"):
        return False
    if path in ("/materials/check", "/api/v1/materials/check"):
        from identity_check import get as check_get
        return check_get(h, path, args)
    if path == "/materials/compare":
        compare(h, args)
    elif path != root:
        r = DATA.get(path[len(root)+1:])
        if not r:
            if api:
                h.reply(404, json_safe({"error":"Unknown compound"}), "application/json")
            else:
                h.reply(404, shell("Unknown compound", INTRO, "/materials",
                                   '<h1>Compound not found</h1><a href="/materials">Search the reference</a>', True))
        elif api:
            h.reply(200, json_safe({"material":r,"scope":SCOPE}), "application/json")
        else:
            profile(h, path, r)
    else:
        q = args.get("q", [""])[0][:150].strip()
        family=args.get("family",[""])[0]
        rows=[r for r in search(q) if not family or r["chemical_class"]==family]
        if api:
            h.reply(200, json_safe({"materials":rows,"count":len(rows),"scope":SCOPE}), "application/json")
        else:
            page_text=args.get("page",["1"])[0]
            page=int(page_text) if re.fullmatch("[1-9][0-9]{0,3}",page_text) else 0
            if page<1 or page>1 and (page-1)*PAGE_SIZE>=len(rows) or family and family not in FAMILIES:
                h.reply(404,shell("Reference page unavailable",INTRO,path,
                        '<h1>Page not found</h1><a href="/materials">Browse compounds</a>',True))
                return True
            render_index(h, q, family, rows, page)
    return True


def render_index(h,q,family,rows,page):
    start=(page-1)*PAGE_SIZE
    visible=rows[start:start+PAGE_SIZE]
    def href(n):
        params={k:v for k,v in (("q",q),("family",family),("page",n if n>1 else "")) if v}
        return "/materials"+("?" + urlencode(params) if params else "")
    options=''.join(f'<option value="{e(k)}"{" selected" if family==k else ""}>{e(k)} ({n})</option>'
                    for k,n in FAMILIES.most_common())
    highlights=''
    if not (q or family) and page==1:
        picks=[('d-limonene','orange'),('citronellol','rose'),('menthol','mint'),('methyl-dihydrojasmonate','jasmine')]
        highlights='<section class="material-picks" aria-label="Featured compounds">'+''.join(
            f'<a href="/materials/{key}"><img width="56" height="56" src="/art/{art}.webp" alt=""><span>{e(DATA[key]["name"])}<small>{DATA[key]["cas"]}</small></span></a>'
            for key,art in picks)+'</section>'
    body=f"""<span class="eyebrow">NIST Chemistry WebBook · Identity index</span>
    <h1>{TITLE}</h1><p>{INTRO}</p>
    <form action="/materials" class="filter pair">
    <label for="compound">Compound search<input id="compound" name="q" maxlength="150" value="{e(q)}" placeholder="Name, CAS, formula or InChIKey"></label>
    <label>Compound group<select name="family"><option value="">All groups ({len(DATA)})</option>{options}</select></label>
    <button>Search</button></form>
    <div class="actions"><a href="/materials/check">Check a name against a CAS number</a>
    <a href="/materials/compare">Compare two compounds</a></div>
    {highlights}<h2 class="section-title">Results ({len(rows)})</h2>"""
    if q or family:
        body+='<p><a href="/materials">Show all compounds</a></p>'
    if visible:
        body+=f'<p>Showing {start+1}–{start+len(visible)} of {len(rows)}</p>'+cards(visible)
        body+='<nav class="actions compound-pages" aria-label="Compound pages">'
        if not (q or family):
            for n in range(1, (len(rows)+PAGE_SIZE-1)//PAGE_SIZE+1):
                if n==page:
                    body+=f'<strong aria-current="page">{n}</strong>'
                else:
                    body+=f'<a href="{e(href(n))}" aria-label="Compound page {n}">{n}</a>'
        if page>1:
            body+=f'<a rel="prev" href="{e(href(page-1))}">Previous page</a>'
        if start+PAGE_SIZE<len(rows):
            body+=f'<a rel="next" href="{e(href(page+1))}">Next page</a>'
        body+='</nav>'
    else:
        body+='<p>No match in this collection. Try a CAS number or a shorter name.</p>'
    node={"@type":"ItemList","itemListElement":[{"@type":"ListItem","position":i,
          "url":r["url"],"name":r["name"]} for i,r in enumerate(visible,start+1)]}
    title=TITLE+(f" · Page {page}" if page>1 else "")
    description = INTRO
    if page > 1 and visible:
        description = f'Compound index page {page}. Browse {visible[0]["name"]} through {visible[-1]["name"]} by CAS number and formula.'
    h.reply(200,shell(title,description,href(page),body+f'<aside>{SCOPE}</aside>',bool(q or family),node,
                      [("Home","/"),(TITLE,"/materials")]))

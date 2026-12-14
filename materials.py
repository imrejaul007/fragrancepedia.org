"""Public chemical identity references, kept separate from supplier and batch claims."""
import re
import unicodedata
from urllib.parse import urlencode

from server import SITE, e, json_safe, shell

# Each pair points to a useful comparison. The formula alone is not a unique key.
_ROWS = [
    ("Benzyl alcohol", "100-51-6", "C7H8O", "Alcohol", "Benzenemethanol", "Phenylmethanol",
     "Phenethyl alcohol has one more carbon in its side chain. Check the full name when a quotation abbreviates either material.",
     "phenethyl-alcohol"),
    ("Benzyl acetate", "140-11-4", "C9H10O2", "Ester", "Benzyl ethanoate", "Phenylmethyl acetate",
     "The acetate and benzoate esters both carry the word benzyl. Check the acid portion of the name before matching a purchase order.",
     "benzyl-benzoate"),
    ("Benzyl benzoate", "120-51-4", "C14H12O2", "Ester", "Benzoic acid, benzyl ester", "Benzoic acid, phenylmethyl ester",
     "A document may put benzoic acid first and list the benzyl ester after a comma. Keep the complete name when searching a supplier spreadsheet.",
     "benzyl-acetate"),
    ("Coumarin", "91-64-5", "C9H6O2", "Lactone", "2H-1-Benzopyran-2-one", "Benzo-α-pyrone",
     "Coumarin is a cyclic ester. Benzyl acetate also has nine carbons and two oxygens, but its hydrogen count and structure differ.",
     "benzyl-acetate"),
    ("Ethyl vanillin", "121-32-4", "C9H10O3", "Aldehyde", "3-Ethoxy-4-hydroxybenzaldehyde", "Ethovan",
     "Look for ethoxy in the systematic name. Vanillin has a methoxy group in the same position. Keep separate inventory codes for the two materials.",
     "vanillin"),
    ("Eugenol", "97-53-0", "C10H12O2", "Phenol", "4-Allyl-2-methoxyphenol", "p-Allylguaiacol",
     "Eugenol and vanillin both contain a phenolic group and a methoxy group. The allyl group distinguishes eugenol from the aldehyde in vanillin.",
     "vanillin"),
    ("Geraniol", "106-24-1", "C10H18O", "Alcohol", "trans-Geraniol", "Geranyl alcohol",
     "The E configuration at the second carbon distinguishes geraniol from nerol. Their molecular formulas are identical. Retain the stereochemical label in your specification.",
     "nerol"),
    ("Linalool", "78-70-6", "C10H18O", "Alcohol", "Linalol", "Linalyl alcohol",
     "Linalool, geraniol and nerol share a formula. In linalool the alcohol group is on carbon three. In geraniol and nerol it is on carbon one.",
     "geraniol"),
    ("Linalyl acetate", "115-95-7", "C12H20O2", "Ester", "Linalool acetate", "Acetic acid linalool ester",
     "Linalool acetate is another name for linalyl acetate. Leaving out the word acetate changes the identity to the parent alcohol.",
     "linalool"),
    ("Nerol", "106-25-2", "C10H18O", "Alcohol", "cis-Geraniol", "Neryl alcohol",
     "The name cis-geraniol refers to nerol. Its Z configuration at the second carbon distinguishes it from geraniol. Preserve cis or Z when copying a label.",
     "geraniol"),
    ("Phenethyl alcohol", "60-12-8", "C8H10O", "Alcohol", "Phenylethyl alcohol", "2-Phenylethanol",
     "Phenylethyl alcohol and phenethyl alcohol identify the same compound. The shorter name benzyl alcohol refers to a different side chain and CAS number.",
     "benzyl-alcohol"),
    ("Vanillin", "121-33-5", "C8H8O3", "Aldehyde", "4-Hydroxy-3-methoxybenzaldehyde", "Vanillic aldehyde",
     "The methoxy group distinguishes vanillin from ethyl vanillin. A vanilla fragrance blend can contain several ingredients, so use the blend’s own product code for orders.",
     "ethyl-vanillin"),
]

TITLE = "Aroma compound reference"
INTRO = "Look up a compound by name, CAS number or molecular formula. Compare identities across labels, quotations and technical documents."
SCOPE = "These entries describe individual compounds. Confirm the composition, purity and suitability of a commercial product with its supplier."
DATA = {}
for name, cas, formula, family, first, second, note, related in _ROWS:
    slug = name.lower().replace(" ", "-")
    DATA[slug] = dict(slug=slug, name=name, cas=cas, formula=formula, chemical_class=family,
                      aliases=[first, second], note=note, compare_with=related,
                      url=SITE + "/materials/" + slug, source="NIST Chemistry WebBook, SRD 69",
                      source_url="https://webbook.nist.gov/cgi/cbook.cgi?ID=" + cas)


def normalize(value):
    return " ".join(re.findall(r"\w+", unicodedata.normalize("NFKC", value).casefold()))


def search(query=""):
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
        number = "".join(terms)
        return [row for row in DATA.values() if number == row["cas"].replace("-", "")]
    matches = []
    for row in DATA.values():
        names = [row["name"], *row["aliases"]]
        tokens = normalize(" ".join(names + [row["cas"], row["cas"].replace("-", ""),
                                            row["formula"], row["chemical_class"]])).split()
        if all(any(word == term or (term.isalpha() and word.startswith(term)) for word in tokens)
               for term in terms):
            exact = normalize(query) in [normalize(n) for n in names]
            matches.append((not exact, row))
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
        f'<p>{e(r["aliases"][0])}</p></article>' for r in rows) + '</div>'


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
            '</dd><dt>Also listed as</dt><dd>' + ' · '.join(map(e, r["aliases"])) + '</dd></dl>')


def profile(h, path, r):
    name = r["name"]
    desc = f'{name} is listed under CAS {r["cas"]} with the molecular formula {r["formula"]}.'
    other = DATA[r["compare_with"]]
    related = [s for s in DATA.values() if s != r and (s["formula"] == r["formula"] or s == other)]
    body = (f'<article class="reference-body"><span class="eyebrow">Compound identity</span>'
            f'<h1>{e(name)}</h1><p class="answer">{e(desc)}</p>{facts(r)}'
            f'<h2>How to distinguish it</h2><p>{e(r["note"])}</p>'
            f'<p><a href="{e(compare_url(r["slug"],other["slug"]))}">Compare {e(name)} and {e(other["name"])}</a></p>'
            f'<h2>Identity source</h2><p>{source_link(r)}</p><aside>{SCOPE}</aside>'
            '<p><a href="/guides/ingredient-identity">Check an ingredient specification</a> · '
            '<a href="/guides/fragrance-oil-documents">Request supplier documents</a></p></article>'
            '<h2 class="section-title">Related compounds</h2>' + cards(related))
    schema = {"@type":"MolecularEntity","name":name,"alternateName":r["aliases"],
              "identifier":{"@type":"PropertyValue","propertyID":"CAS RN","value":r["cas"]},
              "molecularFormula":r["formula"],"sameAs":r["source_url"],"description":desc}
    h.reply(200, shell(f'{name} · CAS {r["cas"]} and molecular formula', desc, path, body, schema=schema,
                       crumbs=[("Home", "/"), (TITLE, "/materials"), (name, path)]))


def get(h, path, args):
    api = path.startswith("/api/v1/")
    root = "/api/v1/materials" if api else "/materials"
    if path != root and not path.startswith(root + "/"):
        return False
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
        rows = search(q)
        if api:
            h.reply(200, json_safe({"materials":rows,"count":len(rows),"scope":SCOPE}), "application/json")
        else:
            body = (f'<span class="eyebrow">NIST Chemistry WebBook · Identity index</span><h1>{TITLE}</h1><p>{INTRO}</p>'
                    '<form action="/materials"><label for="compound">Compound search</label><div class="search">'
                    f'<input id="compound" name="q" maxlength="150" value="{e(q)}" placeholder="Try vanillin, 106-24-1 or C10H18O">'
                    '<button>Search</button></div></form>'
                     '<details class="compare-picker"><summary>Compare two compounds</summary>' + compare_form() + '</details>' +
                    f'<h2 class="section-title">Results ({len(rows)})</h2>')
            if q:
                body += '<p><a href="/materials">Show all compounds</a></p>'
            body += cards(rows) if rows else '<p>No match in this collection. Try a CAS number or a shorter name.</p>'
            node = {"@type":"ItemList","itemListElement":[{"@type":"ListItem","position":i,
                    "url":r["url"],"name":r["name"]} for i,r in enumerate(rows, 1)]}
            h.reply(200, shell(TITLE, INTRO, path, body + f'<aside>{SCOPE}</aside>', bool(q), node,
                               [("Home", "/"), (TITLE, path)]))
    return True

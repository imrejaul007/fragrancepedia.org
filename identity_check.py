"""Read-only cross-check for a chemical name and a CAS number."""
import re
import unicodedata

from server import SITE, e, json_safe, shell

PATH = "/materials/check"
API = "/api/v1/materials/check"
TITLE = "Check an ingredient name against a CAS number"
DESCRIPTION = "Compare a chemical name and CAS number from a label or specification with the aroma compound reference."
METHOD = "https://www.cas.org/training/documentation/chemical-substances/checkdig"
SCOPE = ("A correct check digit only verifies the arithmetic. A name match cannot establish "
         "the contents, quality or suitability of a supplier’s batch.")
MESSAGES = {
    "invalid_format": ("Check the number format", "Use three groups such as 121-33-5 or enter just the digits."),
    "invalid_checksum": ("Check digit mismatch", "Read the number again from the original document. Do not guess a replacement digit."),
    "unknown_cas": ("Number outside this collection", "The check digit passes. This collection has no entry for that number."),
    "unknown_name": ("Name needs review", "The CAS number has a record here. The supplied name is outside our list of exact names and aliases."),
    "mismatch": ("Different compounds", "The name and number point to separate records. Ask the supplier to reconcile them before matching the paperwork."),
    "match": ("Name and number agree", "Both identifiers point to the same reference entry."),
}


def canonical(value):
    return unicodedata.normalize("NFKC", value).translate(
        str.maketrans("‐‑‒–—−", "------")).strip()


def label(value):
    # Preserve punctuation, locants and stereochemical prefixes.
    return " ".join(canonical(value).casefold().split())


def parse_cas(value):
    value = re.sub(r"^cas(?:\s+(?:rn|number))?\s*:?\s*", "", canonical(value), flags=re.I)
    if not re.fullmatch(r"[1-9][0-9]{1,6}(?:-[0-9]{2}-[0-9]|[0-9]{3})", value):
        return None, "invalid_format"
    digits = value.replace("-", "")
    total = sum(n * int(digit) for n, digit in enumerate(digits[-2::-1], 1))
    if total % 10 != int(digits[-1]):
        return None, "invalid_checksum"
    return f"{digits[:-3]}-{digits[-3:-1]}-{digits[-1]}", None


def check(args):
    from materials import DATA
    if set(args) != {"name", "cas"} or any(
            not isinstance(s, str) or not s.strip() or len(s) > 150 for s in args.values()):
        raise ValueError("Provide one chemical name and one CAS number, each up to 150 characters.")
    cas, error = parse_cas(args["cas"])
    name = label(args["name"])
    names = [r for r in DATA.values() if name in {label(n) for n in [r["name"], *r["aliases"]]}]
    numbered = next((r for r in DATA.values() if r["cas"] == cas), None)
    status = (error or ("unknown_cas" if not numbered else "unknown_name" if len(names) != 1
                       else "match" if names[0] == numbered else "mismatch"))
    title, message = MESSAGES[status]
    return dict(status=status, title=title, message=message, by_cas=numbered,
                by_name=names[0] if len(names) == 1 else None, scope=SCOPE, method=METHOD)


def render(values, result):
    from materials import facts, link, source_link, compare_url
    body = f"""<span class="eyebrow">Ingredient identity</span><h1>{TITLE}</h1>
        <p>{DESCRIPTION} Enter only the two public identifiers. Leave out supplier details and batch codes.</p>
        <form action="{PATH}" method="get" class="filter pair">
        <label>Ingredient name<input name="name" maxlength="150" required placeholder="Vanillin"
        value="{e(values.get('name',''))}"></label>
        <label>CAS number<input name="cas" maxlength="150" required placeholder="121-33-5"
        value="{e(values.get('cas',''))}"></label>
        <button>Check identity</button></form>"""
    if result:
        body += f'<aside><strong>{e(result["title"])}</strong><p>{e(result["message"])}</p></aside>'
        if result["status"] == "mismatch":
            url = compare_url(result["by_name"]["slug"], result["by_cas"]["slug"])
            body += f'<p><a href="{e(url)}">Compare these two compounds</a></p>'
        body += '<div class="grid compare">'
        for field, heading in [("by_name","Record for the name"), ("by_cas","Record for the number")]:
            row = result[field]
            if not row or (field == "by_cas" and result["status"] == "match"):
                continue
            if result["status"] == "match":
                heading = "Matching record"
            body += (f'<article class="tile"><span class="eyebrow">{heading}</span>'
                     f'<h2>{link(row)}</h2>{facts(row)}{source_link(row)}</article>')
        body += f'</div><p><a href="{PATH}">Start another check</a></p>'
    else:
        body += ('<h2>Try two examples</h2><div class="grid compare">'
                 '<article class="tile"><h2>Recognise an alternate name</h2>'
                 '<p>Cinnamal is another name for cinnamaldehyde. Check how a shorter label maps to its record.</p>'
                 '<a href="?name=Cinnamal&amp;cas=104-55-2">Check cinnamal</a></article>'
                 '<article class="tile"><h2>Spot a mix-up</h2>'
                 '<p>Geraniol and nerol have the same molecular formula. Try pairing the name geraniol with the CAS number for nerol.</p>'
                 '<a href="?name=Geraniol&amp;cas=106-25-2">See a mismatch</a></article></div>')
    body += f"""<section class="reference-body"><h2>How the check works</h2>
        <p>Start with the digit just before the final digit and multiply it by one.
        Move left, multiplying each earlier digit by the next whole number. The last digit of the sum
        should equal the check digit. See the <a href="{METHOD}">CAS verification method</a>.</p>
        <p>We compare the number with our NIST-linked records and look for an exact name or alias.
        Keep chemical prefixes and punctuation. A trade name or blend may have no entry here.</p>
        <p>{SCOPE}</p><p><a href="/guides/ingredient-identity">Review an ingredient specification</a>
        · <a href="/materials">Browse compounds</a></p></section>"""
    return body


def get(h, path, args):
    try:
        if any(len(v) != 1 for v in args.values()):
            raise ValueError("Repeated parameter")
        values = {k:v[0] for k,v in args.items() if not k.startswith("utm_")}
        result = check(values) if values or path == API else None
    except ValueError as exc:
        if path == API:
            h.reply(400, json_safe({"error":str(exc)}), "application/json")
        else:
            h.reply(400, shell(TITLE, DESCRIPTION, PATH,
                               f'<aside>{e(exc)}</aside>' + render({}, None), True))
        return True
    if path == API:
        h.reply(200, json_safe(result), "application/json")
    else:
        h.reply(200, shell(TITLE, DESCRIPTION, PATH, render(values, result), bool(args),
                           schema={"@type":"WebPage","citation":[METHOD],"url":SITE+PATH},
                           crumbs=[("Home","/"),("Aroma compounds","/materials"),("Check identity",PATH)]))
    return True

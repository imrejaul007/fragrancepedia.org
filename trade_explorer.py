"""One filtered public projection for HTML, REST and MCP. Never query private batches."""
import re
from urllib.parse import urlencode

from server import SITE, db, e, json_safe, shell

NOTE = ("HS 330290 covers industrial odoriferous mixtures across several uses. "
        "Trade values cannot establish retail fragrance oil sales. "
        "A missing observation does not imply zero trade.")
PATH = "/trade-statistics"
API = "/api/v1/trade-statistics"
FIELDS = {"reporter": "reporter_iso", "year": "year", "flow": "flow",
          "classification": "classification"}
PATTERNS = {"reporter": "[A-Z]{3}", "year": "(?:199[0-9]|20[0-9]{2}|2100)",
            "flow": "[MX]", "classification": "H[0-6]", "page": "[1-9][0-9]{0,4}"}
SIZE = 24


def filters(args):
    if set(args) - PATTERNS.keys():
        raise ValueError("Unexpected filter")
    values = {}
    for key, value in args.items():
        if value == "":
            continue
        if not isinstance(value, str) or not re.fullmatch(PATTERNS[key], value.upper()):
            raise ValueError("Invalid " + key)
        values[key] = value.upper()
    return values


def results(args):
    values = filters(args)
    page = int(values.pop("page", "1"))
    conditions = [FIELDS[k] + " = %s" for k in values]
    where = " WHERE " + " AND ".join(conditions) if conditions else ""
    sql = """SELECT DISTINCT ON (reporter_code,year,classification,flow)
             id, reporter_code, reporter_iso, year, classification, commodity_code, flow,
             value_usd, net_weight_kg, is_reported, is_aggregate, reviewed_at,
             methodology, source_url, retrieved_at
             FROM public_trade_indicators""" + where + """
             ORDER BY reporter_code, year, classification, flow, reviewed_at DESC, id DESC"""
    with db() as c:
        rows = c.execute("SELECT * FROM (" + sql + ") AS latest "
                         "ORDER BY year DESC, reporter_iso, flow, classification, id "
                         "LIMIT %s OFFSET %s",
                         [*values.values(), SIZE+1, (page-1)*SIZE]).fetchall()
    return dict(data=rows[:SIZE], filters=values, page=page, page_size=SIZE,
                has_more=len(rows)>SIZE, limitations=NOTE,
                source="UN Comtrade", status="Reviewed observations only")


def render(result):
    values = result["filters"]
    body = ['<span class="eyebrow">UN Comtrade · HS 330290</span>',
            '<h1>Imports and exports of odoriferous mixtures</h1>',
            '<p>'+e(NOTE)+'</p>',
            '<p><a href="/trade-statistics/compare">Compare two years</a> · <a href="/guides/trade-statistics-guide">How to interpret trade figures</a> · '
            '<a href="https://comtrade.un.org/en/data-availability">Check source coverage</a></p>',
            '<form action="/trade-statistics" class="grid" method="get">']
    for key, label, hint in [("reporter","Reporter code (ISO alpha-3)","ARE"),
                             ("year","Calendar year","2024"),
                             ("classification","HS revision","H6")]:
        body.append(f'<label>{label}<input name="{key}" placeholder="{hint}" '
                    f'value="{e(values.get(key,""))}"></label>')
    body.append('<label>Trade flow<select name="flow">')
    for code, name in [("", "Both flows"), ("M", "Imports"), ("X", "Exports")]:
        selected = " selected" if values.get("flow") == code else ""
        body.append(f'<option value="{code}"{selected}>{name}</option>')
    body.append('</select></label><div class="actions"><button>Filter</button>'
                '<a href="/trade-statistics">Reset</a></div></form>')
    if not result["data"]:
        body.append('<aside><strong>No reviewed observations for this selection.</strong>'
                    '<p>Only figures with completed review and permission to share appear here. '
                    'A blank result cannot establish whether a country traded these goods.</p>'
                    '<p><a href="/guides/trade-statistics-guide">Read the methodology</a> · '
                    '<a href="https://comtrade.un.org/en/">Explore UN Comtrade at the source</a></p></aside>')
    else:
        body.append('<h2>Reviewed observations</h2><div class="grid">')
        for row in result["data"]:
            flow = "Imports" if row["flow"] == "M" else "Exports"
            weight = row["net_weight_kg"]
            mass = "Unavailable" if weight is None else f"{weight:,} kg"
            link = ""
            if int(row["year"]) > 1990:
                params = dict(reporter=row["reporter_iso"], year=row["year"], flow=row["flow"],
                              classification=row["classification"])
                link = f'<p><a href="{PATH}/compare?{e(urlencode(params))}">Compare with {int(row["year"])-1}</a></p>'
            body.append(f'''<article class="tile"><span class="eyebrow">{flow} · {e(row["classification"])}</span>
                <h2>{e(row["reporter_iso"])} · {e(row["year"])}</h2>
                <strong>USD {row["value_usd"]:,}</strong><p>Net weight · {mass}</p>
                <p>{e(row["methodology"])}</p><p>Reviewed {e(str(row["reviewed_at"])[:10])}</p>
                <a href="{e(row["source_url"])}">UN Comtrade query</a>{link}</article>''')
        body.append('</div>')
    page = result["page"]
    body.append('<nav class="actions" aria-label="Trade results">')
    for n, label, visible in [(page-1, "Previous", page>1), (page+1, "Next", result["has_more"])]:
        if visible:
            body.append(f'<a href="{PATH}?{e(urlencode(dict(values,page=n)))}">{label}</a>')
    body.append(f'<a href="{API}?{e(urlencode(dict(values,page=page)))}">View JSON</a></nav>')
    return "".join(body)


def get(h, path, args):
    if path not in (PATH, API):
        from trade_compare import get as compare_get
        return compare_get(h, path, args)
    try:
        if any(len(v)!=1 for v in args.values()):
            raise ValueError("Repeated filter")
        result = results({k:v[0] for k,v in args.items() if not k.startswith("utm_")})
    except ValueError as exc:
        h.reply(400, json_safe({"error":str(exc)}), "application/json")
        return True
    if path == API:
        h.reply(200, json_safe(result), "application/json")
    else:
        h.reply(200, shell("HS 330290 trade statistics", NOTE, PATH, render(result),
                           noindex=bool(args) or not result["data"],
                           crumbs=[("Home","/"), ("Trade statistics",PATH)]))
    return True

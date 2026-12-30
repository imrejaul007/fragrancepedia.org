"""Editorial navigation groups. ISO territories are not a count of sovereign states."""
from country_sourcing import COUNTRIES, DATA
from server import SITE, e

PRIORITY = "US CN FR GB SA BR AE DE JP IN IT RU ES MX TR CA KR KW AU QA PL EG NL AR CH SG CZ BE ID TH".split()
REGIONS = {
    "North America": "US CA MX BM GL PM",
    "Central America and Caribbean": "BZ CR SV GT HN NI PA AG AI AW BS BB BQ VG KY CU CW DM DO GD GP HT JM MQ MS PR BL KN LC MF VC SX TT TC VI",
    "South America": "AR BO BR CL CO EC FK GF GY PY PE SR UY VE GS",
    "Western and Northern Europe": "AT BE CH DE FR GB IE NL LU LI MC DK FI IS NO SE AX FO GG IM JE SJ",
    "Southern and Eastern Europe": "AL AD BA BG BY CZ EE ES GR HR HU IT LT LV MD ME MK MT PL PT RO RS RU SI SK SM UA VA GI",
    "Gulf": "AE BH KW OM QA SA",
    "West and Central Asia": "AM AZ CY GE IL IQ IR JO KG KZ LB PS SY TJ TM TR UZ YE",
    "South Asia": "AF BD BT IN LK MV NP PK",
    "East Asia": "CN HK JP KP KR MN MO TW",
    "Southeast Asia": "BN ID KH LA MM MY PH SG TH TL VN",
    "North Africa": "DZ EG EH LY MA SD TN",
    "Sub-Saharan Africa": "AO BF BI BJ BW CD CF CG CI CM CV DJ ER ET GA GH GM GN GQ GW KE KM LR LS MG ML MR MU MW MZ NA NE NG RE RW SC SH SL SN SO SS ST SZ TD TG TZ UG YT ZA ZM ZW",
    "Oceania and remote territories": "AS AU CK FJ FM GU KI MH MP NC NF NR NU NZ PF PG PN PW SB TK TO TV UM VU WF WS AQ BV CC CX HM IO TF"
}
API = "/api/v1/coverage"


def snapshot(connection, names):
    rows = connection.execute("""
        SELECT country_code, count(*) AS total, max(reviewed_at) AS latest,
               count(reviewed_at) AS dated
        FROM records WHERE status='published' AND country_code IS NOT NULL
        GROUP BY country_code
    """).fetchall()
    totals = {r["country_code"]: r for r in rows}
    regions = {code: region for region, group in REGIONS.items() for code in group.split()}
    markets = []
    for code, name in names:
        row = totals.get(code, {})
        guide = COUNTRIES.get(code.lower())
        markets.append(dict(
            code=code, name=name, region=regions.get(code, "Other"),
            priority=code in PRIORITY, published=row.get("total", 0),
            dated_records=row.get("dated", 0),
            latest_review=row["latest"].isoformat() if row.get("latest") else None,
            directory=SITE+"/country-directory/"+code.lower() if row.get("total") else None,
            guide=SITE+"/sourcing/"+code.lower() if guide else None,
            guide_source=guide["source"] if guide else None,
            guide_as_of=guide.get("as_of", DATA["as_of"]) if guide else None))
    return markets


def render(markets):
    priority = sorted((m for m in markets if m["priority"]), key=lambda m: PRIORITY.index(m["code"]))
    body = ('<h1>Country and territory directory</h1>'
            '<p>Find sourcing guides and published records by market. A guide does not confirm local supply. '
            'The latest review date applies to the most recently reviewed record only.</p>'
            '<p><a href="#priority">Priority markets</a> · <a href="#regions">Regional coverage</a> · '
            '<a href="'+API+'">Coverage data (JSON)</a></p>'
            '<h2 id="priority">Priority markets</h2>'
            f'<p>{sum(bool(m["guide"]) for m in priority)} of {len(priority)} have guides. '
            f'{sum(bool(m["published"]) for m in priority)} have published records. '
            'A gap means we have no published coverage of that type.</p><div class="grid">')
    for m in priority:
        code = m["code"].lower()
        body += '<article class="tile"><h3>'+e(m["name"])+'</h3>'
        body += ('<p><a href="/sourcing/'+code+'">Sourcing guide</a> · '+e(m["guide_as_of"])+'</p>'
                 if m["guide"] else '<p>No guide yet</p>')
        body += (f'<p><a href="/country-directory/{code}">Published records ({m["published"]})</a></p>'
                 if m["published"] else '<p>No published records</p>')
        if m["latest_review"]:
            body += '<p>Latest review · '+e(m["latest_review"][:10])+'</p>'
        body += '</article>'
    body += ('</div><h2 id="regions">Regional coverage</h2>'
             '<p>These browsing groups include ISO territories. Open a group to see available links and gaps.</p>')
    for region in dict.fromkeys([*REGIONS, *(m["region"] for m in markets)]):
        group = [m for m in markets if m["region"] == region]
        covered = [m for m in group if m["published"] or m["guide"]]
        body += f'<details><summary>{e(region)} · {len(covered)} of {len(group)} covered</summary><ul>'
        for m in covered:
            code = m["code"].lower()
            body += '<li>'+e(m["name"])
            if m["guide"]:
                body += f' · <a href="/sourcing/{code}">Guide</a>'
            if m["published"]:
                body += f' · <a href="/country-directory/{code}">Records ({m["published"]})</a>'
            body += '</li>'
        body += '</ul>'
        gaps = [e(m["name"]) for m in group if not m["published"] and not m["guide"]]
        if gaps:
            body += '<p>No coverage yet · '+', '.join(gaps)+'</p>'
        body += '</details>'
    return body+'<p><a href="/guides/buyer-rfq">Prepare an international inquiry</a> · <a href="/corrections">Request a correction</a></p>'

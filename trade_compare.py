"""Compare two adjacent annual observations from the reviewed public view."""
from decimal import Decimal, localcontext
from urllib.parse import urlencode

from server import db, e, json_safe, shell
from trade_explorer import NOTE, PATH as EXPLORER, filters

PATH = "/trade-statistics/compare"
API = "/api/v1/trade-statistics/compare"
PARAMS = ("reporter", "year", "flow", "classification")
METHOD = ("Change is the difference in nominal USD from the previous calendar year. "
          "Percentage change uses the previous year's value as its base. "
          "It does not measure a change in demand or prices.")


def selection(args):
    values = filters(args)
    if set(values) != set(PARAMS):
        raise ValueError("Provide reporter, year, flow and classification")
    if int(values["year"]) < 1991:
        raise ValueError("Comparison year must be 1991 or later")
    return {key: values[key] for key in PARAMS}


def compare(args):
    values = selection(args)
    year = int(values["year"])
    with db() as conn:
        rows = conn.execute("""
            SELECT DISTINCT ON (reporter_code, year)
                reporter_code, reporter_iso, year, classification, flow, commodity_code,
                value_usd, is_reported, is_aggregate, reviewed_at, methodology, source_url
            FROM public_trade_indicators
            WHERE reporter_iso=%s AND year IN (%s,%s) AND flow=%s
                AND classification=%s AND commodity_code='330290'
            ORDER BY reporter_code, year, reviewed_at DESC, id DESC""",
            (values["reporter"], year-1, year, values["flow"], values["classification"])
        ).fetchall()
    result = dict(filters=values, observations=rows, change_usd=None, change_percent=None,
                  commodity_code="330290", method=METHOD, limitations=NOTE, source="UN Comtrade")
    if len({r["reporter_code"] for r in rows}) > 1:
        return dict(result, status="ambiguous_reporter")
    if len(rows) != 2 or {r["year"] for r in rows} != {year-1, year}:
        return dict(result, status="missing_observation")
    before, after = [Decimal(str(r["value_usd"])) for r in rows]
    with localcontext() as context:
        context.prec = 64
        delta = after - before
        result["change_usd"] = str(delta)
        if not before:
            return dict(result, status="zero_base")
        result["change_percent"] = format(delta * 100 / before, ".2f")
    return dict(result, status="matched")


def render(result=None):
    args = result["filters"] if result else {}
    year = int(args.get("year", 2025))

    def choice(key, value, label):
        selected = " selected" if args.get(key) == value else ""
        return f'<option value="{value}"{selected}>{label}</option>'

    editions = "".join(choice("classification", "H"+str(i), "H"+str(i)) for i in range(6,-1,-1))
    body = ['<span class="eyebrow">UN Comtrade · HS 330290</span>',
            '<h1>Compare annual trade values</h1>',
            '<p>Choose one economy, flow and HS revision. The comparison uses the selected '
            'year and the year immediately before it.</p>',
            f'''<form class="filter pair" action="{PATH}" method="get">
            <label>Reporter (ISO alpha-3)<input name="reporter" pattern="[A-Za-z]{{3}}"
            maxlength="3" required placeholder="ARE" value="{e(args.get('reporter',''))}"></label>
            <label>Later year<input type="number" name="year" required min="1991" max="2100"
            value="{year}"></label>
            <label>Flow<select name="flow">{choice("flow","M","Imports")}{choice("flow","X","Exports")}</select></label>
            <label>HS revision<select name="classification">{editions}</select></label>
            <button>Compare</button></form>''']
    if result:
        status = result["status"]
        if status == "ambiguous_reporter":
            body.append("<aside>The reporter codes differ. Check the reporting territories before comparing.</aside>")
        else:
            rows = {r["year"]: r for r in result["observations"]}
            flow = "Imports" if args["flow"] == "M" else "Exports"
            body.append(f'<h2>{e(args["reporter"])} · {flow} · {e(args["classification"])}</h2>'
                        '<div class="grid compare">')
            for y in [year-1, year]:
                row = rows.get(y)
                body.append(f'<article class="tile"><span class="eyebrow">{y}</span>')
                if row:
                    reporting = {True:"Reported", False:"Flagged as unreported"}.get(
                        row["is_reported"], "Reporting status unavailable")
                    body.append(f'''<h2>USD {row["value_usd"]:,}</h2>
                        <p>{reporting} · Reviewed {e(str(row["reviewed_at"])[:10])}</p>
                        <p>{e(row["methodology"])}</p>
                        <a href="{e(row["source_url"])}">Source query for {y}</a>''')
                else:
                    body.append("<h2>No reviewed observation</h2>")
                body.append("</article>")
            body.append("</div>")
            if status == "missing_observation":
                body.append("<aside>Change is unavailable until both years have reviewed figures.</aside>")
            else:
                change = Decimal(result["change_usd"])
                pct = ("Percentage unavailable because the starting value is zero."
                       if status == "zero_base" else f'{result["change_percent"]}%')
                body.append(f'<aside><strong>Change in USD {change:+,}</strong> · {pct}</aside>')
        body.append(f'<p><a href="{API}?{e(urlencode(args))}">View comparison as JSON</a></p>')
    body.append(f'<p>{e(METHOD)}</p><p>{e(NOTE)}</p>'
                f'<p><a href="{EXPLORER}">Browse reviewed observations</a> · '
                '<a href="/guides/trade-statistics-guide">Interpreting trade figures</a></p>')
    return "".join(body)


def get(h, path, args):
    if path not in (API, PATH):
        return False
    try:
        if any(len(v) != 1 for v in args.values()):
            raise ValueError("Repeated parameter")
        values = {k:v[0] for k,v in args.items() if not k.startswith("utm_")}
        result = compare(values) if values or path == API else None
    except ValueError as exc:
        h.reply(400, json_safe({"error":str(exc)}), "application/json")
        return True
    if path == API:
        h.reply(200, json_safe(result), "application/json")
    else:
        h.reply(200, shell("Compare annual trade values", METHOD, PATH, render(result),
                          noindex=True, crumbs=[("Home","/"), ("Trade statistics",EXPLORER),
                                                ("Compare years",PATH)]))
    return True

"""A limited educational comparison of two WITS tables per reporter.
No ingestion into the reviewed native HS series, API, or supplier directory.
"""
from decimal import Decimal
from html import escape

PATH = "/reading-trade-data"
# Reported world import values in thousands of USD as displayed by WITS.
# See the dated source links generated for each row below.
REPORTS = {
  "fr": [
    "FRA",
    "1782589.06",
    "1843342.45"
  ],
  "de": [
    "DEU",
    "442273.37",
    "449838.07"
  ],
  "in": [
    "IND",
    "105393.23",
    "160836.21"
  ],
  "gb": [
    "GBR",
    "225903.50",
    "248671.06"
  ],
  "us": [
    "USA",
    "148366.24",
    "187216.42"
  ]
}
BASE = "https://wits.worldbank.org/trade/comtrade/en/country/"


def report(iso, year):
    return f"{BASE}{iso}/year/{year}/tradeflow/Imports/partner/ALL/product/330290"


def comparison(start, end):
    a, b = Decimal(start), Decimal(end)
    if a <= 0 or b < 0:
        raise ValueError("A positive base and a non-negative comparison value are required")
    return f"{a/1000:,.2f}", f"{b/1000:,.2f}", f"{(b-a)*100/a:+.1f}%"


def page():
    from country_sourcing import COUNTRIES
    from server import shell
    rows, references = [], []
    for code, (iso, start, end) in REPORTS.items():
        country = escape(COUNTRIES[code]["country"])
        first, last = report(iso, 2023), report(iso, 2024)
        references.extend([first,last])
        a, b, change = comparison(start, end)
        rows.append(f'<tr><th scope="row"><a href="/sourcing/{code}">{country}</a></th>'
                    f'<td><a href="{first}" aria-label="{country}, 2023, {a} million US dollars">{a}</a></td>'
                    f'<td><a href="{last}" aria-label="{country}, 2024, {b} million US dollars">{b}</a></td>'
                    f'<td>{change}</td></tr>')
    title = "How to read HS 330290 import figures"
    summary = ("Compare reported imports of odoriferous mixtures in five countries in 2023 and 2024. "
               "Learn what the figures can tell a fragrance buyer and where the evidence ends.")
    body = f"""<article class="reference-body">
    <span class="eyebrow">Trade analysis · 15 December 2026</span>
    <h1>{title}</h1>
    <p class="answer">India had the fastest percentage increase among these five reporters.
    France recorded the largest dollar increase. The difference comes from the starting value.
    A smaller proportional change can represent a much larger sum.</p>
    <div role="region" aria-label="Import comparison" tabindex="0" class="trade-scroll">
    <table><caption>Imports from the world, HS 330290, millions of current US dollars.
    Each value links to its source table.</caption>
    <thead><tr><th scope="col">Reporter</th><th scope="col">2023</th>
    <th scope="col">2024</th><th scope="col">Change</th></tr></thead>
    <tbody>{''.join(rows)}</tbody></table></div>
    <h2>Does that measure the size of the fragrance oil market?</h2>
    <p>No. This customs category covers industrial mixtures that can serve several uses.
    A shipment does not identify its eventual formulation, a named buyer or a retail sale.
    Imports also leave out local production. A change in value may reflect price, quantity
    or a different mix of products.</p>
    <h2>How to reproduce the comparison</h2>
    <ol><li>Open a linked value. Confirm the reporter, import flow, year and product code.
    Use the World row once. Adding the individual partners to it would double count trade.</li>
    <li>Divide the value shown in thousands of US dollars by 1,000 to obtain millions.
    Preserve the source precision until the final step.</li>
    <li>Subtract the earlier value from the later value, divide by the earlier value and
    multiply by 100. A missing row supplies no value. A zero base has no percentage change.</li></ol>
    <h2>What should a buyer check next?</h2>
    <p>Ask for product codes, a documented sample and an itemised freight quote.
    Dividing a national customs value by its weight cannot establish a price for a particular blend.</p>
    <p>Figures come from UN Comtrade via World Bank World Integrated Trade Solution (WITS), accessed
    15 December 2026. Fragrancepedia calculated the changes for five selected reporters.
    This historical comparison uses the tables as displayed, with no inflation adjustment.
    It is separate from the reviewed native-classification series. Values may be revised.</p>
    <p><a href="/trade-statistics">Reviewed trade observations</a> ·
    <a href="/sourcing">Country sourcing guides</a> ·
    <a href="https://uncomtrade.org/docs/re-dissemination-of-data/">Source use policy</a></p>
    </article>"""
    return shell(title, summary, PATH, body, schema={"@type":"WebPage","name":title,"citation":references},
                 crumbs=[("Home","/"),("Sourcing","/sourcing"),("Reading trade data",PATH)])

"""Shared presentation for the public reference library."""
from html import escape
from pathlib import Path
from content import POLICIES, SECTIONS

ART = Path(__file__).resolve().parent / 'art'
IMAGES = {p.name: p for p in ART.glob('*.webp')}

def serve_art(handler, path):
    if path in ('/favicon.svg', '/art/mark.svg'):
        handler.reply(200, (ART / 'mark.svg').read_bytes(), 'image/svg+xml')
    elif path.startswith('/art/'):
        file = IMAGES.get(path[5:])
        if file:
            handler.reply(200, file.read_bytes(), 'image/webp')
        else:
            handler.reply(404, 'Image not found', 'text/plain')
    else:
        return False
    return True

def icon(lines):
    return ('<svg width="20" height="20" viewBox="0 0 24 24" fill="none" '
            'stroke="currentColor" stroke-width="1.65" stroke-linecap="round" '
            'stroke-linejoin="round" aria-hidden="true">' + lines + '</svg>')

ARROW = icon('<path d="M3 12h17m-7-7 7 7-7 7"/>')
SEARCH = icon('<circle cx="10.5" cy="10.5" r="7.5"/><path d="m16 16 5 5"/>')
PEN = icon('<path d="m4 16 13-13a3 3 0 0 1 4 4L8 20l-5 1zM15 5l4 4"/>')
MENU = icon('<path d="M2 6h20M2 12h20M2 18h20"/>')
BRAND = ('<a class="brand" href="/"><img src="/art/mark.svg" width="50" height="50" alt="">'
         'Fragrancepedia</a>')
NAV = [('/guides', 'Guides'), ('/glossary', 'Glossary'), ('/materials', 'Compounds'),
       ('/calculators', 'Calculators'), ('/answers', 'Answers'), ('/sourcing', 'Sourcing'), ('/#directory', 'Directory')]

def header(path):
    links = ''
    for url, label in NAV:
        current = ' aria-current="page"' if path == url or path.startswith(url+'/') else ''
        links += f'<a href="{url}"{current}>{label}</a>'
    return f"""<header><div class="wrap mast">{BRAND}
    <nav aria-label="Main">{links}</nav>
    <div class="utilities"><a class="find" href="{'/#q' if path == '/' else '/search'}" aria-label="Search Fragrancepedia">{SEARCH}</a>
    <a class="contribute" href="/about">About us</a>
    <details class="mobile-nav"><summary aria-label="Menu">{MENU}</summary>
    <nav aria-label="Mobile">{links}<a href="/about">About</a><a href="/corrections">Corrections</a></nav>
    </details></div></div></header>"""

def footer():
    groups = {
        'Library': [('faq','Frequently asked questions'), ('research','Research center'), ('guides','Reference guides'), ('materials','Aroma compounds'),
                    ('calculators','Calculators'), ('tools','Tools'), ('languages','Language availability'),
                    ('sources','Sources'), ('glossary','Glossary'), ('answers','Referenced answers')],
        'Industry': [('country-directory','Countries'), ('sourcing','Country sourcing guides'),
                     ('buyer-listing','Buyer consent guide'), ('reading-trade-data','Compare import figures'),
                     ('guides/trade-statistics-guide','Interpreting trade data'),
                     ('guides/supplier-verification','Check a supplier'),
                     ('guides/buyer-rfq','Prepare a quotation request'),
                     ('supplier-evaluations','Evaluation methodology'), ('developers','Open data & API')],
        'Fragrancepedia': [(k,v[0]) for k,v in POLICIES.items()],
    }
    html = ''
    for label, entries in groups.items():
        links = ''.join(f'<a href="/{url}">{escape(text)}</a>' for url,text in entries)
        html += f'<div><strong>{label}</strong>{links}</div>'
    return (f'<footer><div class="wrap"><div>{BRAND}<p>Free fragrance oil reference</p>'
            f'<p><a href="/corrections">Report a correction</a></p></div>{html}</div></footer>')

FEATURES = [
    ('materials', 'Aroma compounds', 'Find a name, CAS number or formula.', 'M4 7l8-5 8 5v10l-8 5-8-5z M8 9l4-2.5 M16 9v6 M8 15l4 2.5'),
    ('guides', 'Reference guides', 'Read a specification or plan a trial.', 'M12 6Q8 3 2 4v15q6-1 10 2 4-3 10-2V4Q16 3 12 6v15'),
    ('calculators', 'Calculators', 'Calculate dilution, load and cost.', 'M8 2h8 M10 2v7L3 20q0 2 2 2h14q2 0 2-2L14 9V2 M7 14h10'),
    ('sourcing', 'Country guides', 'Compare local buying terms and quotes.', 'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0 M2 12h20 M12 2q-9 10 0 20 9-10 0-20'),
]
READS = [
    ('fragrance-oil-vs-essential-oil','citrus','The basics','Fragrance oils and essential oils compared'),
    ('candle-trial','candle','Applications','How to plan a candle fragrance trial'),
    ('supplier-verification','oud','Sourcing','What to check before choosing a supplier'),
]
GROUPS = {
    'Ingredients': [('materials','Compound index'), ('materials/check','Check a CAS number'),
                    ('guides/oud-and-agarwood','Oud and agarwood'), ('guides/white-musk','White musk')],
    'Applications': [('guides/fine-fragrance-oil-trials','Fine fragrance'), ('guides/candle-trial','Candles'),
                     ('guides/laundry-detergent-fragrance-evaluation','Laundry'), ('guides/soap-fragrance-oil-selection','Soap')],
    'Buying oils': [('country-directory','Countries'), ('guides/buy-fragrance-oils-wholesale','Wholesale buying'),
                    ('guides/price-per-kg','Compare prices'), ('guides/buyer-rfq','Request a quotation')],
    'Evidence': [('guides/fragrance-oil-documents','Documents'), ('guides/ifra-certificate','IFRA certificates'),
                 ('guides/sample-evaluation','Sample evaluation'), ('guides/research-methodology','Research methods')],
}


def directory(published=()):
    columns = ''
    for title, entries in GROUPS.items():
        links = ''.join(f'<a href="/{key}">{escape(label)}</a>' for key,label in entries)
        columns += f'<div><h3>{escape(title)}</h3>{links}</div>'
    records = ''.join(f'<a href="/{section_path(k)}">{escape(SECTIONS[k][0])}</a>'
                      for k in sorted(published) if k in SECTIONS)
    if records:
        records = '<h3>Published collections</h3><div class="actions">'+records+'</div>'
    return f'<section id="directory" class="wrap block"><h2>Topic directory</h2><div class="columns">{columns}</div>{records}</section>'


def section_path(kind):
    return {"countries":"country-directory","fragrances":"catalogue"}.get(kind,kind)


def home(published=()):
    from materials import DATA
    from country_sourcing import COUNTRIES
    from reference_data import GUIDE_DATA
    from professional_tools import TOOLS
    totals = (len(DATA), len(GUIDE_DATA), len(TOOLS), len(COUNTRIES))
    features = ''.join(f"""
        <a href="/{slug}" class="feature entry">
        <div class="symbol">{icon('<path d="'+drawing+'"/>')} {count} {unit}</div>
        <h3>{label}{ARROW}</h3><p>{copy}</p></a>"""
        for (slug,label,copy,drawing),count,unit in zip(FEATURES,totals,("profiles","articles","tools","markets")))
    reads = ''.join(f"""
        <a href="/guides/{slug}" class="feature"><div class="frame"><img loading="lazy" src="/art/{art}.webp" alt="" width="760" height="504"></div>
        <span class="eyebrow">{label}</span><h3>{title}</h3></a>""" for slug, art, label, title in READS)
    return f"""
    <section class="cover"><div class="wrap spread">
      <div class="intro"><span class="eyebrow">Free reference library</span>
      <h1>Fragrance oil<br><em>encyclopedia</em></h1>
      <p>Identify aroma compounds, check supplier documents and calculate fragrance loads.</p>
      <form role="search" action="/search">{SEARCH}
      <input type="search" name="q" id="q" aria-label="Search Fragrancepedia" placeholder="Name, CAS number or topic…" maxlength="150" required>
      <button>Search</button></form>
      <div class="examples"><strong>Try</strong><a href="/materials/vanillin">Vanillin</a><a href="/guides/ifra-certificate">IFRA certificates</a><a href="/guides/fragrance-load">Fragrance load</a></div></div>
      <img class="plate" src="/art/folio.webp" srcset="/art/folio-small.webp 660w, /art/folio.webp 1200w" sizes="(max-width: 740px) 100vw, 58vw" width="1200" height="800" fetchpriority="high" alt="Amber oil in a glass flask with a magnolia flower and vanilla pods">
    </div></section>
    <section class="wrap block"><div class="section-head"><h2>Explore the library</h2><a href="#directory">All topics {ARROW}</a></div>
      <div class="columns">{features}</div>
      <nav class="shortcuts" aria-label="Quick tools"><strong>Quick tools</strong>
      <a href="/materials/check">Check a CAS number</a><a href="/calculators/wax-load">Calculate candle load</a>
      <a href="/guides/buyer-rfq">Prepare a quote request</a><a href="/developers">Open data &amp; API</a></nav></section>
    <section class="reading"><div class="wrap block"><div class="section-head"><h2>Selected guides</h2><a href="/guides">All guides {ARROW}</a></div>
      <div class="columns">{reads}</div></div></section>
    <section class="wrap compare-call"><div><span class="eyebrow">Compound spotlight</span>
      <h2>Geraniol or nerol?</h2><p>These aroma compounds share a molecular formula. See how their CAS numbers distinguish them on a supplier specification.</p>
      <a href="/materials/compare?first=geraniol&amp;second=nerol">Compare compounds {ARROW}</a></div>
      <img loading="lazy" src="/art/rose.webp" width="412" height="412" alt="Pink roses"></section>
    {directory(published)}<div class="wrap sources"><a href="/sources">Browse reference sources {ARROW}</a></div>"""

GUIDE_ART = {
    'what-is-ifra':'book',
    'oud-and-agarwood':'oud', 'white-musk':'flowers',
    'buy-fragrance-oils-wholesale':'oud', 'supplier-verification':'resin', 'fragrance-oil-documents':'book',
    'ifra-certificate':'jasmine', 'fragrance-load':'lab', 'candle-trial':'candle', 'sample-evaluation':'oil',
    'price-per-kg':'cardamom', 'trade-statistics-guide':'globe', 'ingredient-identity':'vetiver',
    'buyer-rfq':'rose', 'research-methodology':'book', 'fragrance-oil-vs-essential-oil':'citrus',
    'fine-fragrance-oil-trials':'perfume', 'roll-on-perfume-oil-sourcing':'flowers',
    'soap-fragrance-oil-selection':'mint', 'reed-diffuser-oil-selection':'candle',
    'room-linen-spray-oil-selection':'lavender', 'laundry-detergent-fragrance-evaluation':'orange',
    'cosmetic-fragrance-selection':'jasmine', 'fragrance-oil-packaging-compatibility':'oil',
    'fragrance-oil-storage-stability':'lab', 'eu-fragrance-allergen-label-review':'flowers',
    'canada-cosmetic-notification-review':'book',
}

def guide_index(guides):
    cards = ''.join(f"""<article class="tile"><div class="frame">
        <img src="/art/{GUIDE_ART.get(key,'book')}.webp" alt="" width="760" height="504" loading="lazy"></div>
        <h2><a href="/guides/{key}">{escape(item['title'])}</a></h2><p>{escape(item['answer'])}</p></article>"""
        for key,item in guides.items())
    return ('<h1>Fragrance oil reference library</h1><p>Practical sourcing and documentation checklists with links to primary sources.</p>'
            '<div class="guide-filter" hidden><label>Filter guides <input type="search" placeholder="Try candles, IFRA or sourcing"></label><output aria-live="polite"></output></div>'
            f'<div class="grid guides">{cards}</div>')

def illustrate(path,body):
    section = path.split('/')[1]
    slug = path.rsplit('/',1)[-1]
    if section == 'guides' and slug in GUIDE_ART:
        picture = GUIDE_ART[slug]
    elif section == 'materials' and slug != 'compare':
        picture = {'geraniol':'rose','phenethyl-alcohol':'rose','linalool':'lavender',
                   'nerol':'citrus','linalyl-acetate':'lavender','benzyl-acetate':'jasmine',
                   'd-limonene':'orange','l-limonene':'citrus','citronellol':'rose','menthol':'mint',
                   'l-menthol':'mint','cis-jasmone':'jasmine','methyl-dihydrojasmonate':'jasmine',
                   'methyl-jasmonate':'jasmine','alpha-terpineol':'lavender','eucalyptol':'cardamom'}.get(slug,'lab')
    elif path in ('/calculators','/country-directory','/trade-statistics','/about','/sources','/tools'):
        picture = {'calculators':'lab','country-directory':'globe','trade-statistics':'globe',
                   'about':'flowers','sources':'book','tools':'oil'}[section]
    elif section in SECTIONS:
        picture = {'ingredients':'cardamom','fragrances':'perfume','chemicals':'lab','applications':'candle',
                   'testing':'lab','countries':'globe','research':'book','suppliers':'oud'}.get(section,'flowers')
    else:
        return body
    return f'<img class="inset" alt="" src="/art/{picture}.webp" width="760" height="504">' + body

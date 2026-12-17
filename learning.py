"""Public editorial resources, separate from the database of original studies."""
from server import SITE, e, shell, json_safe
from reference_data import GUIDE_DATA

QUESTIONS = {
    "Sourcing and quotations": {
        "buy-fragrance-oils-wholesale":"How do I buy fragrance oils wholesale?",
        "supplier-verification":"How can I check a fragrance oil supplier?",
        "buyer-rfq":"What should I include in a request for quotation?",
        "price-per-kg":"How can I compare fragrance oil prices per kilogram?",
        "sample-evaluation":"How do I compare samples from different suppliers?",
        "fragrance-oil-vs-essential-oil":"How do I distinguish fragrance oil from essential oil?",
        "oud-and-agarwood":"What do oud and agarwood mean on a quotation?",
        "white-musk":"What does white musk mean on a supplier list?",
    },
    "Documents and identity": {
        "fragrance-oil-documents":"Which documents should I request for a fragrance oil?",
        "what-is-ifra":"What is IFRA?",
        "ifra-certificate":"Who issues an IFRA conformity certificate?",
        "ingredient-identity":"How do I check the identity of a fragrance ingredient?",
        "eu-fragrance-allergen-label-review":"Where do I check EU fragrance allergen labelling requirements?",
        "canada-cosmetic-notification-review":"Where can I check cosmetic notification guidance for Canada?",
    },
    "Applications and testing": {
        "fragrance-load":"How is fragrance load calculated?",
        "candle-trial":"How do I test fragrance oil in a candle?",
        "fine-fragrance-oil-trials":"How do I evaluate a concentrate for fine fragrance?",
        "roll-on-perfume-oil-sourcing":"Is a roll-on perfume oil a finished product?",
        "soap-fragrance-oil-selection":"How do I choose fragrance oil for soap?",
        "reed-diffuser-oil-selection":"What should I test in a reed diffuser?",
        "room-linen-spray-oil-selection":"How do I evaluate a fragrance for room or linen spray?",
        "laundry-detergent-fragrance-evaluation":"How do I test fragrance retention after washing?",
        "cosmetic-fragrance-selection":"How do I select a fragrance for a cosmetic product?",
        "fragrance-oil-packaging-compatibility":"How do I test packaging compatibility?",
        "fragrance-oil-storage-stability":"How should fragrance oils be stored?",
    },
    "Research and trade": {
        "research-methodology":"How can I make a repeatable fragrance comparison?",
        "trade-statistics-guide":"How do I interpret HS 330290 import figures?",
    },
}


def entries(query=""):
    from knowledge import tokens
    words=tokens(query)
    for topic, group in QUESTIONS.items():
        for slug,question in group.items():
            guide=GUIDE_DATA[slug]
            if query and (not words or not words <= tokens(" ".join([topic,question,guide["title"],guide["answer"]]))):
                continue
            yield dict(topic=topic,slug=slug,question=question,answer=guide["answer"],
                       url=SITE+"/guides/"+slug,sources=guide["sources"])


def faq(h,p,a):
    if p not in ("/faq","/api/v1/faq"):
        return False
    query=a.get("q",[""])[0].strip()[:150]
    rows=list(entries(query))
    if p.startswith("/api/"):
        h.reply(200,json_safe(dict(count=len(rows),questions=rows)),"application/json")
        return True
    title="Fragrance oil questions and answers"
    body=('<h1>'+title+'</h1><p>Choose a question to read the short answer, full guide and sources.</p>'
          '<form class="filter" method="get"><label>Filter questions <input name="q" maxlength="150" value="'+e(query)+'"></label>'
          '<button>Filter</button> <a href="/faq">All questions</a></form>'
          '<p><a href="/answers">Ask a question</a> · <a href="/research">Research center</a> · <a href="/sourcing">Country guides</a></p>')
    if not rows:
        body+='<p>No matching questions. Try a single term such as candle or IFRA.</p>'
    for topic in QUESTIONS:
        items=[r for r in rows if r["topic"]==topic]
        if not items:
            continue
        body+='<h2>'+e(topic)+'</h2>'
        for r in items:
            refs=" · ".join('<a href="'+e(url)+'">'+e(name)+'</a>' for name,url in r["sources"])
            body+=('<details class="tile" id="'+r["slug"]+'"><summary><strong>'+e(r["question"])+'</strong></summary>'
                   '<p>'+e(r["answer"])+'</p><p><a href="/guides/'+r["slug"]+'">Read the guide</a></p><p>'+refs+'</p></details>')
    schema=None if query else {"@type":"FAQPage","mainEntity":[
        {"@type":"Question","name":r["question"],"acceptedAnswer":{"@type":"Answer","text":r["answer"],"url":r["url"]}}
        for r in rows]}
    h.reply(200,shell(title,"Sourced answers for fragrance oil buyers and formulators.",p,body,bool(query),schema=schema,
                      crumbs=[("Home","/"),("FAQ",p)]))
    return True


def research():
    return """<article class="reference-body">
    <p>Start with the question you want to answer. Each example below identifies the evidence to collect and the limits of the comparison.</p>
    <h2>Are two quotations comparable?</h2>
    <p>Suppose seller A quotes $60 for 500 g plus $15 shipping. Seller B quotes $135 for 1 kg plus $20 shipping. The delivered prices are $150/kg and $155/kg before duties. Seller A costs less per kilogram on those terms. A 1 kg order from A could change the freight rate, so request both quotes for the same quantity and destination.</p>
    <p><a href="/guides/price-per-kg">Normalize a quote</a> · <a href="/calculators">Calculators</a> · <a href="/guides/buyer-rfq">Request comparable terms</a></p>
    <h2>Does a sample perform consistently?</h2>
    <p>Assign blind codes to the samples. Write down the application, product lot, base, evaluation interval and comparison criteria before testing. Keep one reference sample unchanged. Repeat the comparison on another day and record disagreements alongside the result.</p>
    <p>A result applies to the tested samples and conditions. Report changes to the formulation and packaging separately. A sample preference alone cannot establish safety or batch consistency.</p>
    <p><a href="/guides/research-methodology">Design a comparison</a> · <a href="/guides/sample-evaluation">Sample evaluation</a> · <a href="/studies">Study registry</a></p>
    <h2>Do two labels describe the same material?</h2>
    <p>Record each label exactly as printed. Compare its identifiers with the <a href="/materials/check">identity checker</a> and check the original specification. Keep a conflict unresolved until the issuer explains it. A matching compound identifier cannot establish the composition of a commercial blend.</p>
    <h2>How did reported imports change?</h2>
    <p>Use the <a href="/reading-trade-data">five-market import comparison</a> to follow the 2023 and 2024 source tables. Match the reporter, trade flow, commodity classification and units before calculating a change. Mark a missing observation as unavailable. The broad commodity group includes industrial uses outside retail fragrance oils.</p>
    <p><a href="/trade-statistics">Reviewed trade observations</a> · <a href="/sources">Source directory</a> · <a href="/editorial">Editorial policy</a> · <a href="/faq">Questions and answers</a></p>
    </article>"""

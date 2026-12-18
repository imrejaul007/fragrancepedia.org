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
    <section id="workbench" aria-labelledby="lab-title">
<style>
#workbench{border:1px solid #a4bcb4;border-radius:16px;padding:clamp(12px,3vw,28px);background:#f4f9f6;color:#153c35;margin:24px 0}
#workbench .fields{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,170px),1fr));gap:14px}
#workbench :is(input,select){width:100%;min-width:0;box-sizing:border-box;padding:10px;border:1px solid #79978d;background:white;color:#153c35;border-radius:6px}
#workbench label{display:block;font-size:15px;margin:6px 0}
#workbench details{padding:14px 0;border-top:1px solid #bed2ca}
#workbench summary{font-weight:bold;cursor:pointer}
#workbench output{display:block;font-weight:bold;margin:14px 0;overflow-wrap:anywhere}
#workbench button{background:#15483f;color:white;padding:10px 15px;border:0;border-radius:8px;cursor:pointer;margin:4px}
</style>
<h2 id="lab-title">Research workbench</h2>
<p>Use anonymous sample codes. Calculations run in this browser. Download your notes before leaving. Nothing here submits a listing or publishes a study.</p>
<details open><summary>Compare delivered costs per kilogram</summary>
<p>Use one currency and destination. Enter the full goods subtotal and all additional costs for each order. Enter zero only for known zero extras.</p>
<div class="fields"><label>Currency code<input maxlength="3" value="USD"></label></div>
<h3>Quote A</h3><div class="fields"><label>Net grams<input type="number" min="0" step="any" aria-label="A Net grams"></label><label>Goods subtotal<input type="number" min="0" step="any" aria-label="A Goods subtotal"></label><label>Freight, duties and fees<input type="number" min="0" step="any" aria-label="A Freight, duties and fees"></label></div><h3>Quote B</h3><div class="fields"><label>Net grams<input type="number" min="0" step="any" aria-label="B Net grams"></label><label>Goods subtotal<input type="number" min="0" step="any" aria-label="B Goods subtotal"></label><label>Freight, duties and fees<input type="number" min="0" step="any" aria-label="B Freight, duties and fees"></label></div>
<button type="button">Load worked example</button><output aria-live="polite"></output></details>
<details><summary>Record a two-session blind comparison</summary>
<p>Keep the code key separate until both sessions are recorded. Set one criterion before starting. Compare the same coded pair under the same conditions on two dates. Record a missing observation separately from a tie.</p>
<div class="fields"><label>Protocol code<input maxlength="100"></label><label>Blind code A<input maxlength="100"></label><label>Blind code B<input maxlength="100"></label><label>Application and base<input maxlength="100"></label><label>Lot codes<input maxlength="100"></label><label>Criterion<input maxlength="100"></label><label>Evaluation interval<input maxlength="100"></label><label>Session 1 date<input type="date"></label><label>Session 1 preference<select><option value="">Unrecorded</option><option>A</option><option>B</option><option>Tie</option></select></label><label>Session 2 date<input type="date"></label><label>Session 2 preference<select><option value="">Unrecorded</option><option>A</option><option>B</option><option>Tie</option></select></label></div>
<output aria-live="polite"></output><p>Two observations describe this pair only. They cannot establish safety, consistency across batches or a market preference.</p></details>
<details><summary>Calculate trade value changes</summary><p>Use matching reporter, partner, flow, classification and units. Leave missing values blank. <a href="/reading-trade-data">Check the worked comparison</a>.</p>
<div class="fields"><label>Series and source<input maxlength="180"></label><label>Earlier value<input type="number" min="0" step="any"></label><label>Later value<input type="number" min="0" step="any"></label></div><output aria-live="polite"></output></details>
<button type="button">Download notes (JSON)</button><button type="button">Clear entries</button>
<noscript>Enable JavaScript for calculations. The worked examples below remain available.</noscript>
<script>
(()=>{
const root=document.getElementById('workbench'), panels=[...root.querySelectorAll('details')];
const fields=p=>[...p.querySelectorAll('input,select')], [demo,save,clear]=root.querySelectorAll('button');
const fmt=n=>n.toLocaleString('en-US',{maximumFractionDigits:4}),valid=v=>v!==''&&Number.isFinite(+v)&&+v>=0&&+v<=1e12;
function update(){
const [q,s,t]=panels.map(p=>fields(p).map(i=>i.value.trim()));
const show=(i,msg)=>panels[i].querySelector('output').textContent=msg;
const [unit,...v]=q;
if(v.some(n=>+n>100000000)||!/^[A-Za-z]{3}$/.test(unit)||!v.every(valid)||[0,1,3,4].some(i=>+v[i]<0.01))show(0,'Enter a three-letter currency, weights and subtotals of at least 0.01, and non-negative extras. Limit each amount to 100 million.');
else{
const cost=i=>Math.round((+v[i+1]+ +v[i+2])*1000/+v[i]*100)/100;
const a=cost(0),b=cost(3);
show(0,unit.toUpperCase()+' per kg · A '+fmt(a)+' · B '+fmt(b)+' · '+(a===b?'Equal to the nearest cent':(a<b?'A':'B')+' costs less by '+fmt(Math.abs(a-b)))+(+v[0]!==+v[3]?'. Different quantities. Confirm freight and pricing for the same weight.':''));
}
show(1,s.some(x=>!x)?'Complete both sessions to compare.':s[1].toLowerCase()===s[2].toLowerCase()?'Use two distinct codes.':s[7]>=s[9]?'Session 2 must be on a later date.':s[8]===s[10]?'Both sessions recorded '+s[8]+'.':'Results differ. Keep both observations and review the conditions.');
const [,x,y]=t;
show(2,![x,y].every(valid)?'Two reported non-negative values are required.':+x===0?'Change '+fmt(+y)+'. Percentage undefined from zero.':+x<0.0001?'Rescale both values to larger numbers.':'Change '+fmt(y-x)+' · '+fmt(100*(y-x)/x)+'%'+(t[0]?'':' · Record the series before sharing.'));
}
root.addEventListener('input',update);
demo.onclick=()=>{fields(panels[0]).forEach((f,i)=>f.value=String(['USD',500,60,15,1000,135,20][i]));update()};
clear.onclick=()=>{panels.flatMap(fields).forEach(f=>f.value='');update()};
save.onclick=()=>{
const notes=panels.map(p=>({topic:p.querySelector('summary').textContent,inputs:Object.fromEntries(fields(p).map(f=>[f.getAttribute('aria-label')||f.parentElement.firstChild.textContent,f.value])),result:p.querySelector('output').textContent}));
const link=document.createElement('a');link.href=URL.createObjectURL(new Blob([JSON.stringify({created:new Date(),notes},null,2)],{type:'application/json'}));link.download='fragrancepedia-notes.json';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),2000);
};update();
})();
</script></section>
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

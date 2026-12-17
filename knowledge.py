"""Curated definitions and extractive reference retrieval, not generated advice."""
import re,unicodedata
from server import SITE,e,shell,json_safe
from glossary_data import TERMS
from reference_data import GUIDE_DATA

STOP=set("what is are the a an of for how to can i do does please me tell about in and or with my should which where".split())
PLURALS = {"candles":"candle","oils":"oil","fragrances":"fragrance","suppliers":"supplier",
           "samples":"sample","certificates":"certificate","soaps":"soap","diffusers":"diffuser",
           "perfumes":"perfume","sprays":"spray","documents":"document","oudh":"oud"}
def tokens(value):
    words = re.findall(r"\w+",unicodedata.normalize("NFKC",str(value)).casefold())
    return {PLURALS.get(w,w) for w in words if w not in STOP}
def glossary_rows():
    return [dict(v,slug=k,url=SITE+"/glossary/"+k,status="editorial definition; not product-specific advice") for k,v in TERMS.items()]
def score(q,title,aliases,body):
    qt=tokens(q)
    if not qt:return 0
    tt=tokens(title+" "+" ".join(aliases))
    bt=tokens(body)
    hit=qt&(tt|bt)
    if not hit or len(hit)/len(qt)<0.6:return 0
    if any(qt == tokens(term) for term in [title,*aliases]):
        return 8
    return (len(qt&tt)*4+len(hit))/len(qt)
def glossary_search(q=""):
    rows=glossary_rows()
    if not q.strip():return sorted(rows,key=lambda r:r["title"])
    out=[(score(q,r["title"],r["aliases"],r["definition"]),r) for r in rows]
    return [r for s,r in sorted(out,key=lambda x:(-x[0],x[1]["title"])) if s]
def answer(q):
    q=q.strip()
    if not q or len(q)>300:raise ValueError("Enter a question of 1–300 characters")
    # Explicitly distinguish source retrieval from model-generated or product-specific advice.
    from materials import EXACT_NAMES, EXACT_CAS, question_subject, search
    from identity_check import label
    subject = question_subject(q)
    exact = EXACT_NAMES.get(label(subject)) or EXACT_CAS.get(subject)
    hits = [exact] if exact else search(q)[:4]
    candidates=[]
    if not exact:
        from country_sourcing import COUNTRIES, matching_country
        from learning import QUESTIONS
        code=matching_country(q)
        words=tokens(q)
        if code:
            market=COUNTRIES[code]
            phrase=" ".join(q.casefold().split())
            if (phrase in {v.casefold() for v in market["queries"]} or
                    (words & {"supplier","manufacturers","wholesale","sourcing","buy","import","distributor","manufacturer"}
                     and words & {"perfume","fragrance","oil","supplier","attar"})):
                candidates.append((9,dict(title="Sourcing in "+market["country"],
                    excerpt=market["advice"],url=SITE+"/sourcing/"+code,type="sourcing",
                    sources=[[market["source_title"],market["source"]]],
                    qualification="Editorial buying guidance. Check availability directly with the seller.")))
        for group in QUESTIONS.values():
            for slug, question in group.items():
                if words and words==tokens(question):
                    guide=GUIDE_DATA[slug]
                    candidates.append((9,dict(title=question,excerpt=guide["answer"],url=SITE+"/guides/"+slug,
                        sources=guide["sources"],type="guide",qualification="Editorial guidance for the stated application.")))
    for r in ([] if exact else glossary_rows()):
        s=score(q,r["title"],r["aliases"],r["definition"])
        if s:candidates.append((s,dict(title=r["title"],excerpt=r["definition"],qualification=r["qualification"],url=r["url"],sources=r["sources"],type="glossary")))
    from reference_library import guide_score
    for k,v in ([] if exact else GUIDE_DATA.items()):
        s=guide_score(q,k,v)
        if s:candidates.append((s,dict(title=v["title"],excerpt=v["answer"],url=SITE+"/guides/"+k,sources=v["sources"],type="guide",qualification="Editorial guidance; not product-specific certification.")))
    for i,r in enumerate(hits):
        candidates.append((10 if exact else 6-i/10,dict(title=r["name"],excerpt=f'{r["name"]}: CAS {r["cas"]}, molecular formula {r["formula"]}.',url=r["url"],sources=[[r["source"],r["source_url"]]],type="compound",qualification="Identity reference only; does not authenticate a supplier batch.")))
    candidates.sort(key=lambda x:(-x[0],x[1]["title"]))
    results=[]
    seen=set()
    for _,item in candidates:
        if item["url"] not in seen:
            seen.add(item["url"])
            results.append(item)
        if len(results)==5:
            break
    return {"query":q,"status":"references_found" if results else "insufficient_reference_coverage","references":results,"method":"Lexical retrieval of existing curated excerpts; no generated factual claims or personalized safety decisions.","limitations":"Related references may not answer the complete question. No supplier endorsement, universal usage limit or live stock information."}
def get(h,p,a):
    if p not in ("/glossary","/answers","/api/v1/glossary","/api/v1/answers") and not p.startswith(("/glossary/","/api/v1/glossary/")):return False
    q=a.get("q",[""])[0].strip()
    if "glossary" in p:q=q[:300]
    api=p.startswith("/api/")
    if p in ("/answers","/api/v1/answers"):
        if len(q)>300 and not api:
            h.reply(400,shell("Question too long","Shorten the question.",p,'<h1>Use up to 300 characters</h1><a href="/answers">Try again</a>',True))
            return True
        try:r=answer(q) if q else {"status":"enter_question","references":[]}
        except ValueError as ex:h.reply(400,json_safe({"error":str(ex)}),"application/json");return True
        if q and any(item["type"]=="sourcing" for item in r["references"]):
            from country_sourcing import matching_country
            from server import listing
            words=tokens(q)
            role=words & {"supplier","manufacturer","manufacturers","buyer","buyers","importer","importers"}
            if role in ({"supplier"},{"manufacturer"},{"manufacturers"}):
                kind="suppliers" if "supplier" in role else "manufacturers"
                code=matching_country(q).upper()
                for row in reversed(listing(kind,"",code,1)[:3]):
                    r["references"].insert(1,dict(title=row["title"],excerpt=row["summary"],
                        type="business",url=SITE+"/"+kind+"/"+row["slug"],
                        qualification="Related by business location only. Confirm the product and dispatch address.",
                        sources=[[row["source_title"],row["source_url"]]]))
                r["references"]=r["references"][:5]
        if q:
            h.retrieval = "references" if r["references"] else "empty"
        if api:h.reply(200,json_safe(r),"application/json");return True
        body='<h1>Find answers in Fragrancepedia</h1><p>Search existing referenced definitions, guides and chemical identities. This is not a generative chatbot or a product safety assessor.</p><form method="get"><label>Question<input name="q" maxlength="300" value="'+e(q)+'" required></label><button>Find references</button></form>'
        body+='<p><a href="/faq">Browse frequently asked questions</a> · <a href="/research">Research center</a> · <a href="/sourcing">Country sourcing guides</a></p>'
        if q:
            body+='<h2>Reference results</h2>'+(''.join('<article class="tile"><h3><a href="'+e(x["url"])+'">'+e(x["title"])+'</a></h3><p>'+e(x["excerpt"])+'</p><p>'+e(x["qualification"])+'</p><p>'+ ' · '.join('<a href="'+e(u)+'">'+e(t)+'</a>' for t,u in x["sources"])+'</p></article>' for x in r["references"]) or '<aside>No sufficiently relevant reference found. Do not infer an answer from missing evidence.</aside>')
        h.reply(200,shell("Fragrance questions and source references","Search editorial reference excerpts","/answers",body,bool(q),crumbs=[("Home","/"),("Answers","/answers")]));return True
    root="/api/v1/glossary" if api else "/glossary"
    if p==root:
        rows=glossary_search(q)
        if api:h.reply(200,json_safe({"terms":rows,"count":len(rows)}),"application/json");return True
        body='<h1>Fragrance oil technical glossary</h1><p>Editorial definitions and practical distinctions with primary source links.</p><form method="get"><label>Search terms<input name="q" value="'+e(q)+'" maxlength="300"></label><button>Search</button></form><div class="grid">'+''.join('<article class="tile"><h2><a href="/glossary/'+e(r["slug"])+'">'+e(r["title"])+'</a></h2><p>'+e(r["definition"])+'</p></article>' for r in rows)+'</div>'
        h.reply(200,shell("Fragrance oil glossary","Technical fragrance terminology",p,body,bool(q),crumbs=[("Home","/"),("Glossary",p)]));return True
    slug=p[len(root)+1:];r=TERMS.get(slug)
    if not r:h.reply(404,"Unknown term","text/plain");return True
    if api:h.reply(200,json_safe(dict(r,slug=slug,url=SITE+"/glossary/"+slug)),"application/json");return True
    body='<article class="reference-body"><span class="eyebrow">'+e(r["category"])+' · Editorial definition</span><h1>'+e(r["title"])+'</h1><p><strong>'+e(r["definition"])+'</strong></p><h2>Practical interpretation</h2><p>'+e(r["qualification"])+'</p><h2>Related terminology</h2><p>'+e(", ".join(r["aliases"]))+'</p><h2>References</h2><ul>'+''.join('<li><a href="'+e(u)+'">'+e(t)+'</a></li>' for t,u in r["sources"])+'</ul><p><a href="/guides/'+e(r["related"])+'">Read related guide</a> · <a href="/glossary">All definitions</a></p></article>'
    h.reply(200,shell(r["title"],r["definition"],p,body,schema={"@type":"DefinedTerm","name":r["title"],"description":r["definition"],"inDefinedTermSet":SITE+"/glossary","citation":[u for t,u in r["sources"]]},crumbs=[("Home","/"),("Glossary","/glossary"),(r["title"],p)]));return True

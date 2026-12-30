"""Experimental stateless JSON-RPC MCP compatibility endpoint (2025-11-25)."""
from server import listing,json_safe,SITE
from content import SECTIONS
VERSION="2025-11-25"
STR={"type":"string","maxLength":150}
TOOLS=[
 {"name":"search_fragrance_knowledge","description":"Search public source-reviewed records, not private drafts.","inputSchema":{"type":"object","properties":{"q":STR,"kind":{"type":"string","enum":list(SECTIONS)},"country":STR},"additionalProperties":False}},
 {"name":"find_fragrance_suppliers","description":"Find reviewed supplier and manufacturer profiles by exact application and market.","inputSchema":{"type":"object","properties":{"application":STR,"country":STR},"additionalProperties":False}},
 {"name":"get_record","description":"Retrieve a published record with source attribution and public profile data.","inputSchema":{"type":"object","properties":{"kind":{"type":"string","enum":list(SECTIONS)},"slug":STR},"required":["kind","slug"],"additionalProperties":False}},
 {"name":"get_market_observations","description":"Get aggregated reviewed wholesale observations, not fabricated market estimates.","inputSchema":{"type":"object","properties":{},"additionalProperties":False}}
]
for name,desc,kind in [
    ("find_fragrance_buyers","Find explicitly opted-in published buyer profiles.","buyers"),
    ("get_ingredient_profiles","Search reviewed fragrance ingredient records.","ingredients"),
    ("get_research_evidence","Search source-reviewed research, not unpublished studies.","research"),
    ("lookup_regulations","Search reviewed regulatory records; not legal advice.","regulations"),
    ("get_documentation","Search reviewed technical documentation records.","documentation")]:
    TOOLS.append({"name":name,"description":desc,"inputSchema":{"type":"object","properties":{"q":STR,"country":STR},"additionalProperties":False}})
TOOLS.extend([
 {"name":"get_supplier_evaluations","description":"Get published evidence-based comparisons, if governance gate permits.","inputSchema":{"type":"object","properties":{"group":STR},"required":["group"],"additionalProperties":False}},
 {"name":"get_customer_experiences","description":"Retrieve moderated public reviews without private customer details.","inputSchema":{"type":"object","properties":{"supplier":STR},"required":["supplier"],"additionalProperties":False}}
])
TOOLS.extend([
 {"name":"search_reference_guides","description":"Find educational editorial guides with sources and direct answers.","inputSchema":{"type":"object","properties":{"q":STR},"additionalProperties":False}},
 {"name":"get_reference_guide","description":"Retrieve full educational guide with sections and primary references.","inputSchema":{"type":"object","properties":{"slug":STR},"required":["slug"],"additionalProperties":False}},
 {"name":"get_trade_statistics","description":"Read reviewed HS 330290 trade. Use ISO alpha-3, year, M or X, H0 to H6 and a page number.","inputSchema":{"type":"object","properties":{"reporter":STR,"year":STR,"flow":STR,"classification":STR,"page":STR},"additionalProperties":False}}
])
TOOLS.append({"name":"find_fragrance_profiles","description":"Find reviewed fragrance mixture profiles; not stock or safety certification.","inputSchema":{"type":"object","properties":{"q":STR,"application":STR,"family":STR,"country":STR},"additionalProperties":False}})
TOOLS.append({"name":"search_aroma_compounds","description":"Look up an individual compound by CAS number, name, formula or full Standard InChIKey. Includes NIST source links. Returns 24 per page starting at page 1. For identity only.","inputSchema":{"type":"object","properties":{"q":STR,"page":STR,"family":STR},"additionalProperties":False}})
TOOLS.append({"name":"check_compound_identity",
              "description":"Cross-check one exact chemical name or alias against a CAS number. Unknown entries are inconclusive. Never use this to authenticate a batch.",
              "inputSchema":{"type":"object","properties":{"name":STR,"cas":STR},
                             "required":["name","cas"],"additionalProperties":False}})
TRADE_PAIR = ["reporter", "year", "flow", "classification"]
TOOLS.append({"name":"compare_trade_years",
              "description":"Compare reviewed nominal USD values for one HS 330290 reporter and the previous year. Use ISO alpha-3, later year, M or X and H0 to H6. Check status before interpreting change.",
              "inputSchema":{"type":"object","properties":{key:STR for key in TRADE_PAIR},
                             "required":TRADE_PAIR,"additionalProperties":False}})
TOOLS.extend([{"name":"search_fragrance_glossary","description":"Retrieve editorial fragrance terminology with source links.","inputSchema":{"type":"object","properties":{"q":STR},"additionalProperties":False}},{"name":"find_referenced_answers","description":"Retrieve relevant existing excerpts; no generated answer or supplier safety judgment.","inputSchema":{"type":"object","properties":{"q":STR},"required":["q"],"additionalProperties":False}}])
TOOLS.append({"name":"search_research_studies","description":"Find registered protocols and reviewed public research summaries. Protocols alone are not findings.","inputSchema":{"type":"object","properties":{"q":STR},"additionalProperties":False}})
def handle(h,msg):
    def send(result=None,error=None,status=200):
        obj={"jsonrpc":"2.0","id":msg.get("id") if isinstance(msg,dict) else None}
        if error:obj["error"]=error
        else:obj["result"]=result
        h.reply(status,json_safe(obj),"application/json")
    def err(code,message,status=200):return send(error={"code":code,"message":message},status=status)
    if not isinstance(msg,dict) or msg.get("jsonrpc")!="2.0":return err(-32600,"Invalid request",400)
    if h.headers.get_content_type()!="application/json":return err(-32600,"JSON required",415)
    version=h.headers.get("MCP-Protocol-Version")
    if version and version not in ("2025-03-26","2025-06-18",VERSION):return err(-32600,"Unsupported protocol version",400)
    m=msg.get("method");p=msg.get("params",{})
    if not isinstance(p,dict):return err(-32602,"Invalid params")
    if "id" not in msg:h.reply(202,"","application/json");return
    if m=="initialize":return send({"protocolVersion":p.get("protocolVersion") if p.get("protocolVersion") in ("2025-03-26","2025-06-18",VERSION) else VERSION,"capabilities":{"tools":{}},"serverInfo":{"name":"fragrancepedia","version":"0.2.0"}})
    if m=="ping":return send({})
    if m=="tools/list":return send({"tools":TOOLS})
    if m!="tools/call":return err(-32601,"Unknown method")
    name=p.get("name");args=p.get("arguments",{})
    if not isinstance(args,dict) or any(not isinstance(v,str) or len(v)>150 for v in args.values()):return err(-32602,"Invalid arguments")
    from platform_ext import matching,get_record,observations
    if name=="search_fragrance_knowledge":
        k=args.get("kind");country=args.get("country","").upper()
        if k and k not in SECTIONS:return err(-32602,"Invalid kind")
        data=listing(k,args.get("q",""),country)[:24]
    elif name=="find_fragrance_suppliers":data=matching(args.get("application",""),args.get("country","").upper())
    elif name=="get_record":
        if args.get("kind") not in SECTIONS or not args.get("slug"):return err(-32602,"Missing record identity")
        data=get_record(args["kind"],args["slug"])
    elif name=="get_market_observations":data=observations()
    elif name in ("find_fragrance_buyers","get_ingredient_profiles","get_research_evidence","lookup_regulations","get_documentation"):
        kinds={"find_fragrance_buyers":"buyers","get_ingredient_profiles":"ingredients","get_research_evidence":"research","lookup_regulations":"regulations","get_documentation":"documentation"}
        data=listing(kinds[name],args.get("q",""),args.get("country","").upper())[:24]
    elif name=="get_supplier_evaluations":
        from reputation import rankings
        data=rankings(args.get("group",""))
    elif name=="get_customer_experiences":
        from reputation import reviews
        data=reviews(args.get("supplier",""))
    elif name=="check_compound_identity":
        from identity_check import check
        try:
            data=check(args)
        except ValueError as exc:
            return err(-32602,str(exc))
    elif name=="search_aroma_compounds":
        from materials import search
        page=args.get("page","1")
        if set(args)-{"q","family","page"} or not page.isascii() or not page.isdecimal() or not 1<=int(page)<=1000:
            return err(-32602,"Use q, family and a positive page.")
        start=(int(page)-1)*24
        data=[r for r in search(args.get("q","")) if not args.get("family") or r["chemical_class"]==args["family"]][start:start+24]
    elif name=="search_reference_guides":
        from reference_library import search
        data=search(args.get("q",""))
    elif name=="get_reference_guide":
        from reference_data import GUIDE_DATA
        data=GUIDE_DATA.get(args.get("slug",""))
        if data:data=dict(data,url=SITE+"/guides/"+args["slug"],status="educational editorial guide; not independently tested")
    elif name=="compare_trade_years":
        from trade_compare import compare
        try:
            data=compare(args)
        except ValueError as exc:
            return err(-32602,str(exc))
    elif name=="get_trade_statistics":
        from trade_explorer import results
        try:
            data=results(args)
        except ValueError as exc:
            return err(-32602,str(exc))
        data["observations"]=data.pop("data")
    elif name=="find_fragrance_profiles":
        from catalogue import find
        data=find(q=args.get("q",""),application=args.get("application",""),family=args.get("family",""),country=args.get("country","").upper())[:24]
    elif name=="search_fragrance_glossary":
        from knowledge import glossary_search
        data=glossary_search(args.get("q",""))
    elif name=="find_referenced_answers":
        from knowledge import answer
        try:data=answer(args.get("q",""))
        except ValueError as exc:return err(-32602,str(exc))
    elif name=="search_research_studies":
        from research_registry import search
        data=search(args.get("q",""))
    else:return err(-32602,"Unknown tool")
    return send({"content":[{"type":"text","text":json_safe({"data":data,"notice":"Source rights apply; no endorsement or safety certification."})}],"isError":False})
def openapi():
    paths={}
    for path,desc,params in [
        ("/api/v1/records","Search reviewed records",["kind","q","country","page"]),
        ("/api/v1/record/{kind}/{slug}","Get reviewed record",["kind","slug"]),
        ("/api/v1/export","Cursor-based public metadata export",["after"]),
        ("/api/v1/match","Supplier profile matching",["application","country"]),
        ("/api/v1/market","Aggregate market observations",[]),
        ("/api/v1/buyers","Find opted-in buyer profiles",["q","country"]),
        ("/api/v1/rankings","Published supplier comparisons",["group"]),
        ("/api/v1/reviews","Moderated customer experiences",["supplier"]),
        ("/api/v1/materials","Look up compounds by name, CAS number, molecular formula or Standard InChIKey",["q","family"]),
        ("/api/v1/materials/check","Check an exact chemical name or alias and a CAS number",["name","cas"]),
        ("/api/v1/materials/{slug}","Get a compound identity with NIST source",["slug"]),
        ("/api/v1/glossary","Search editorial definitions",["q"]),
        ("/api/v1/glossary/{slug}","Get one source-linked definition",["slug"]),
        ("/api/v1/answers","Retrieve existing reference excerpts",["q"]),
        ("/api/v1/studies","Search public study registry",["q","page"]),
        ("/api/v1/studies/{slug}","Retrieve registered protocol or reviewed results",["slug"]),
        ("/api/v1/guides","Search source-linked editorial guides",["q"]),
        ("/api/v1/fragrances","Search source-reviewed fragrance profiles",["q","application","family","country","page"]),
        ("/api/v1/guide/{slug}","Retrieve educational guide",["slug"]),
        ("/api/v1/trade-statistics","Reviewed HS 330290 trade statistics, 24 rows per page",["reporter","year","flow","classification","page"]),
        ("/api/v1/trade-statistics/compare","Compare with the prior year in nominal USD for one reporter, flow and HS revision",TRADE_PAIR),
        ("/api/v2/materials","Compact compound index, 24 profiles per page. Use v1 for a full export.",["q","family","page"]),
        ("/api/v1/coverage","Published record counts, guide sources and latest review by ISO alpha-2 country or territory",["country"]),
        ("/api/v1/sourcing","Market research guides, searchable by two-letter country code",["country"])
    ]:
        paths[path]={"get":{"summary":desc,"parameters":[{"name":x,"in":"path" if "{"+x+"}" in path else "query","required":"{"+x+"}" in path,"schema":{"type":"string"}} for x in params],"responses":{"200":{"description":"Source-attributed public data"},"400":{"description":"Invalid request"}}}}
    for endpoint in ("/api/v1/trade-statistics/compare","/api/v1/materials/check"):
        for field in paths[endpoint]["get"]["parameters"]:
            field["required"]=True
    from identity_check import MESSAGES
    paths["/api/v1/materials/check"]["get"]["responses"]["200"] = {
        "description":"Identity check in the curated reference. Only match indicates agreement.",
        "content":{"application/json":{"schema":{"type":"object","required":["status"],
            "properties":{"status":{"type":"string","enum":list(MESSAGES)}}}}}}

    paths["/api/v1/materials/{slug}"]["get"]["responses"]["404"]={"description":"Unknown compound"}
    from professional_tools import TOOLS as calculators, DESCRIPTIONS, limits, evaluate
    from urllib.parse import urlencode
    for slug, (title, inputs) in calculators.items():
        params = [{"name":k,"in":"query","required":True,"example":v,"schema":limits(slug,k),
                   "description":k.replace("_"," ")} for k,v in inputs.items()]
        example = evaluate(slug,{k:[str(v)] for k,v in inputs.items()})
        result = {"type":"object","required":list(example),
                  "properties":{k:{"type":"string","example":v} for k,v in example.items()}}
        schema = {"type":"object","required":["tool","result","limitations","error"],
                  "properties":{"tool":{"const":slug},"result":result,"limitations":{"type":"string"},"error":{"type":"null"}}}
        path = "/api/v1/calculate/"+slug
        paths[path] = {"get":{"summary":title,"operationId":"calculate_"+slug.replace("-","_"),
            "description":DESCRIPTIONS[slug]+" Use one currency throughout. Example "+path+"?"+urlencode(inputs),
            "parameters":params,"responses":{"200":{"description":"Decimal strings rounded to four places",
            "content":{"application/json":{"schema":schema}}}}}}
    lists = {"records":"records","export":"records","fragrances":"records","match":"matches","market":"observations",
             "buyers":"buyers","rankings":"assessments","reviews":"reviews","materials":"materials","glossary":"terms",
             "answers":"references","studies":"studies","guides":"guides","coverage":"markets","sourcing":"countries","trade-statistics":"data"}
    for path, spec in paths.items():
        responses = spec["get"]["responses"]
        field = lists.get(path.rsplit("/",1)[-1])
        schema = {"type":"object"}
        if field:
            schema.update(required=[field],properties={field:{"type":"array","items":{"type":"object"}}})
        responses["200"].setdefault("content",{"application/json":{"schema":schema}})
        for code,label in [("400","Invalid request"),("404","Unknown resource"),("503","Service unavailable")]:
            responses[code] = {"description":label,"content":{"application/json":{"schema":{
                "type":"object","required":["error"],"properties":{"error":{"type":"string"}}}}}}
    return {"openapi":"3.1.0","info":{"title":"Fragrancepedia public API","version":"0.2.0"},"servers":[{"url":SITE}],"paths":paths}

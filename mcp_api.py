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
    else:return err(-32602,"Unknown tool")
    return send({"content":[{"type":"text","text":json_safe({"data":data,"notice":"Source rights apply; no endorsement or safety certification."})}],"isError":False})
def openapi():
    paths={}
    for path,desc,params in [
        ("/api/v1/records","Search reviewed records",["kind","q","country","page"]),
        ("/api/v1/record/{kind}/{slug}","Get reviewed record",["kind","slug"]),
        ("/api/v1/export","Cursor-based public metadata export",["after"]),
        ("/api/v1/match","Supplier profile matching",["application","country"]),
        ("/api/v1/market","Aggregate market observations",[])
    ]:
        paths[path]={"get":{"summary":desc,"parameters":[{"name":x,"in":"path" if "{"+x+"}" in path else "query","required":"{"+x+"}" in path,"schema":{"type":"string"}} for x in params],"responses":{"200":{"description":"Source-attributed public data"},"400":{"description":"Invalid request"}}}}
    return {"openapi":"3.1.0","info":{"title":"Fragrancepedia public API","version":"0.2.0"},"servers":[{"url":SITE}],"paths":paths}

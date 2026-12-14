import json,urllib.request,urllib.error
BASE="http://127.0.0.1:18372"
def get(path):
    with urllib.request.urlopen(BASE+path,timeout=15) as r:return r.read().decode()
for p in ("/","/healthz","/suppliers","/country-directory","/country-directory/ae","/tools?mode=finished&mass=1000&pct=10&price=20","/api/v1/records","/api/v1/export","/api/v1/market","/openapi.json","/sitemap.xml","/sitemaps/core.xml","/supplier-evaluations","/api/v1/rankings","/api/v1/reviews","/api/v1/buyers","/robots.txt","/submit","/calculators","/calculators/unit-price?price=25&mass_g=100","/api/v1/calculate/unit-price?price=25&mass_g=100","/languages","/lang/fr","/trade-statistics","/api/v1/trade-statistics"):
    assert get(p),p
assert json.loads(get("/api/v1/records"))["records"]==[]
assert "100.0" in get("/tools?mode=finished&mass=1000&pct=10&price=20")
for p in ("/admin","/api/v1/record/suppliers/does-not-exist"):
    try:get(p);raise AssertionError(p)
    except urllib.error.HTTPError as e:assert e.code==404
req=urllib.request.Request(BASE+"/api/mcp",data=json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/list"}).encode(),headers={"Content-Type":"application/json"})
with urllib.request.urlopen(req) as r:
    names={t["name"] for t in json.load(r)["result"]["tools"]}
    assert {"search_fragrance_knowledge","find_fragrance_suppliers","get_record","get_market_observations","find_fragrance_buyers","get_ingredient_profiles","get_research_evidence","lookup_regulations","get_documentation","get_supplier_evaluations","get_customer_experiences"} <= names
print("Public smoke checks passed")

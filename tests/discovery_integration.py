import json,urllib.request,urllib.error
from xml.etree import ElementTree as ET
B="http://127.0.0.1:18372"
def get(p):
    with urllib.request.urlopen(B+p,timeout=15) as r:return r.read().decode()
home=get("/")
assert 'https://fragrancepedia.org/#organization' in home
assert 'Skip to content' in home
assert "OAI-SearchBot" in get("/robots.txt")
ET.fromstring(get("/feed.xml"))
ET.fromstring(get("/sitemaps/core.xml"))
assert "/guides" in get("/sitemaps/core.xml")
assert json.loads(get("/.well-known/fragrancepedia.json"))["mcp"]["status"]=="experimental read-only"
assert json.loads(get("/api/v1/guides"))["guides"]
assert 'rel="canonical"' in get("/guides")
print("Discovery and reference checks passed")

assert "/guides/buy-fragrance-oils-wholesale" in get("/search?q=wholesale")
assert json.loads(get("/api/v1/guide/fragrance-load"))["sources"]
req=urllib.request.Request(B+"/api/mcp",data=json.dumps({"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"search_reference_guides","arguments":{"q":"wholesale"}}}).encode(),headers={"Content-Type":"application/json"})
with urllib.request.urlopen(req) as r:assert "buy-fragrance-oils-wholesale" in json.dumps(json.load(r))

check = "/materials/check?name=Geraniol&cas=106-25-2"
assert "Different compounds" in get(check)
assert json.loads(get("/api/v1"+check))["status"] == "mismatch"
assert "/materials/check" in get("/sitemaps/core.xml")
assert "/materials/geranyl-acetate" in get("/sitemaps/core.xml")
assert json.loads(get("/api/v1/materials?q=HIGQPQRQIQDZMP-DHZHZOJOSA-N"))["materials"][0]["cas"]=="105-87-3"
print("Ingredient identity, structure lookup and sitemap checks passed")

# Verify the same HTTP release contract used for staging and production.
import subprocess, sys
subprocess.run([sys.executable, "scripts/check_public_release.py", "--origin", B], check=True)

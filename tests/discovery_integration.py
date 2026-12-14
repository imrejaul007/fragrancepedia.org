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

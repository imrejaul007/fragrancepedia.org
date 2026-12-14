"""Run against the loopback application. No data or role changes."""
import json
from xml.etree import ElementTree
from urllib.parse import urlsplit
from urllib.error import HTTPError
from urllib.request import Request, urlopen

BASE = "http://127.0.0.1:18372"
API = "/api/v1/trade-statistics"


def read(path, body=None):
    req = Request(BASE+path, data=json.dumps(body).encode() if body else None,
                  headers={"Content-Type":"application/json"})
    with urlopen(req, timeout=10) as response:
        return response.read().decode()


assert json.loads(read("/healthz"))["status"] == "ok"
public = json.loads(read(API))
assert public["page_size"] == 24 and len(public["data"]) <= 24
for row in public["data"]:
    assert not set(row).intersection({"rights_note","payload","reviewer","operator"})
html = read("/trade-statistics")
sitemap = ElementTree.fromstring(read("/sitemaps/core.xml"))
paths = {urlsplit(loc.text).path for loc in sitemap.findall(".//{*}loc")}
assert "/guides/trade-statistics-guide" in paths
if not public["data"]:
    assert "No reviewed observations" in html and "noindex" in html
    assert "/trade-statistics" not in paths
else:
    assert "/trade-statistics" in paths
try:
    read(API+"?flow=invalid")
    raise AssertionError("Invalid flow accepted")
except HTTPError as exc:
    assert exc.code == 400
args = dict(reporter="ARE", year="2024", flow="M", classification="H6")
filtered = json.loads(read(API+"?reporter=ARE&year=2024&flow=M&classification=H6"))
assert filtered["filters"] == args
mcp = json.loads(read("/api/mcp", dict(jsonrpc="2.0", id=1, method="tools/call",
                     params=dict(name="get_trade_statistics", arguments=args))))
result = json.loads(mcp["result"]["content"][0]["text"])["data"]
assert result["observations"] == filtered["data"] and result["filters"] == args
print("Health, trade page, sitemap, filters, REST and MCP passed. Public first page size", len(public["data"]))

import json,urllib.request
B="http://127.0.0.1:18372"
def get(p):
    with urllib.request.urlopen(B+p,timeout=15) as r:return r.read().decode()
assert json.loads(get("/api/v1/glossary"))["count"]==40
assert "/glossary/sds" in get("/sitemaps/core.xml")
assert "Safety data sheet" in get("/glossary/sds")
assert json.loads(get("/api/v1/answers?q=what+is+an+SDS"))["references"]
assert json.loads(get("/api/v1/answers?q=xyzqzz"))["status"]=="insufficient_reference_coverage"
print("Knowledge routes and evidence retrieval passed")

faq=json.loads(get("/api/v1/faq"))
assert faq["count"]==27 and all(r["sources"] for r in faq["questions"])
assert 'FAQPage' in get("/faq") and 'noindex,follow' in get("/faq?q=ifra")
assert 'index,follow' in get("/research") and '$150/kg' in get("/research")
assert all(path in get("/sitemap-core.xml") for path in ("/faq","/research"))
assert json.loads(get("/api/v1/answers?q=fragrance+oil+suppliers+in+Canada"))["references"][0]["url"].endswith("/sourcing/ca")
print("FAQ, research and country discovery passed")

"""Read-only checks run against an app instance, including the public reverse proxy."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET


def fetch(origin, path, expected=200):
    try:
        response = urlopen(Request(origin+path,headers={"User-Agent":"Fragrancepedia-Release-Check/1.0"}),timeout=15)
    except HTTPError as exc:
        response = exc
    with response:
        if response.status != expected:
            raise ValueError(f"{path} expected {expected}, got {response.status}")
        return response.read().decode("utf-8")


def verify(origin, read=fetch):
    def get(path,status=200):
        return read(origin,path,status)

    def require(condition,message):
        if not condition:
            raise ValueError(message)

    index = ET.fromstring(get("/sitemap.xml"))
    maps = [loc.text for loc in index.findall(".//{*}loc")]
    require(any(url.endswith("/sitemap-core.xml") for url in maps),"Missing root-level core sitemap")
    core = ET.fromstring(get("/sitemap-core.xml"))
    locations = [loc.text for loc in core.findall(".//{*}loc")]
    require(len(set(locations))==len(locations),"Duplicate core URLs")
    data = json.loads((Path(__file__).resolve().parents[1]/"data"/"country-search-intent.json").read_text())
    for path in ["/sourcing","/reading-trade-data"]+["/sourcing/"+r["code"] for r in data["countries"]]:
        require(any(url.endswith(path) for url in locations), "Missing from sitemap "+path)
        require('content="index,follow"' in get(path), "Not indexable "+path)
    require(json.loads(get("/api/v1/sourcing?country=ng"))["countries"][0]["code"]=="ng","Sourcing query failed")
    require("/sourcing" in get("/llms.txt"),"Discovery link missing")
    require("OAI-SearchBot" in get("/robots.txt"),"Check crawler policy")
    for slug in ["geraniol","vanillin"]:
        data=json.loads(get("/api/v1/answers?q=What+is+"+slug+"%3F"))
        require(data["references"] and data["references"][0]["url"].endswith("/materials/"+slug),"Incorrect answer for "+slug)
    prefix = "/api/v1/calculate/finished-load?finished_g=1234&"
    require(json.loads(get(prefix+"percent=7"))["result"]["fragrance_g"]=="86.3800","Calculation failed")
    require("percentage" in json.loads(get(prefix+"percentage=7",400))["error"],"Invalid input accepted")
    get("/calculators/archive/finished-load",404)
    require("issues/new" in get("/corrections"),"Correction route missing")
    return {"child_sitemaps":len(maps),"core_urls":len(locations),"status":"pass"}


def verify_directory(origin, read=fetch):
    """Confirm profiles agree across API pagination, HTML, schema and sitemaps."""
    from urllib.parse import urlsplit
    from html import escape
    import re
    def get(path):
        return read(origin,path,200)
    def require(ok, reason):
        if not ok:
            raise ValueError(reason)
    def urls(path):
        return [l.text for l in ET.fromstring(get(path)).findall(".//{*}loc")]
    paths = [urlsplit(url).path for url in urls("/sitemap.xml")]
    record_urls = {url for p in paths if re.fullmatch(r"/sitemap-records-\d+\.xml",p) for url in urls(p)}
    expected = json.loads((Path(__file__).resolve().parents[1]/"data"/"business-release.json").read_text())
    index = {}
    counts = {}
    for kind in ("suppliers","manufacturers"):
        page = 1
        while True:
            batch = json.loads(get("/api/v1/records?kind="+kind+"&page="+str(page)))
            for row in batch["records"]:
                require(row["kind"]==kind and row["slug"] not in index,"Repeated or incorrect API record")
                index[row["slug"]] = row
            if not batch["has_more"]:
                break
            require(batch["records"] and page < 1000,"Invalid directory pagination")
            page += 1
        counts[kind] = sum(r["kind"]==kind for r in index.values())
        require('content="index,follow"' in get("/"+kind),"Missing directory "+kind)
    for entry in expected:
        slug = entry["slug"]
        row = index[slug]
        path = "/"+row["kind"]+"/"+slug
        page = get(path)
        require(row["country_code"]==entry["country_code"], "Location mismatch "+path)
        require(any(urlsplit(u).path==path and ('rel="canonical" href="'+u+'"') in page for u in record_urls),
                "Missing sitemap URL or canonical "+path)
        require('content="index,follow"' in page and 'Claim-level sources' in page, "Evidence missing "+path)
        for ref in entry["refs"]:
            require('href="'+escape(ref["url"])+'"' in page, "Missing citation "+path)
        scripts = re.findall(r'<script[^>]*type="application/ld\\+json"[^>]*>(.*?)</script>',page,re.S)
        graph = [n for script in scripts for n in json.loads(script).get("@graph",[])]
        require(any(n.get("@type")=="Organization" and n.get("identifier")=="FP-"+str(row["id"])
                    for n in graph),"Missing organization schema "+path)
    require("/corrections" in get("/buyer-listing"),"Missing buyer withdrawal instructions")
    return dict(counts, reviewed_profiles=len(expected))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--origin",default="http://127.0.0.1:18372")
    parser.add_argument("--check-directory",action="store_true")
    args=parser.parse_args()
    origin=args.origin.rstrip("/")
    result={"origin":origin,"checked_at":datetime.now(timezone.utc).isoformat()}
    try:
        result.update(verify(origin))
        if args.check_directory:
            result.update(verify_directory(origin))
    except (ValueError,KeyError,IndexError,URLError,OSError,ET.ParseError) as exc:
        result.update(status="fail",reason=str(exc))
    print(json.dumps(result,ensure_ascii=False))
    sys.exit(int(result["status"]!="pass"))

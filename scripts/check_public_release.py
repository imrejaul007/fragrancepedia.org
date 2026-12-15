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


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--origin",default="http://127.0.0.1:18372")
    origin=parser.parse_args().origin.rstrip("/")
    result={"origin":origin,"checked_at":datetime.now(timezone.utc).isoformat()}
    try:
        result.update(verify(origin))
    except (ValueError,KeyError,IndexError,URLError,OSError,ET.ParseError) as exc:
        result.update(status="fail",reason=str(exc))
    print(json.dumps(result,ensure_ascii=False))
    sys.exit(int(result["status"]!="pass"))

"""Check only the public site. Report endpoints independently and omit response bodies."""
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

ORIGIN = "https://fragrancepedia.org"
CHECKS = {
    "/": lambda s: "fragrancepedia" in s.lower() and "<h1" in s.lower(),
    "/api/v1/records": lambda s: isinstance(json.loads(s).get("records"), list),
    "/robots.txt": lambda s: "OAI-SearchBot" in s,
    "/sitemap.xml": lambda s: any(node.text in {ORIGIN + "/sitemap-core.xml", ORIGIN + "/sitemaps/core.xml"}
                                 for node in ET.fromstring(s).findall(".//{*}loc")),
}


def check(path, open_url=urlopen):
    start = time.monotonic()
    result = {"path": path, "ok": False}
    try:
        req = Request(ORIGIN + path, headers={"User-Agent": "Fragrancepedia-Uptime/1.0"})
        with open_url(req, timeout=10) as response:
            result["http"] = response.status
            if response.geturl() != ORIGIN + path:
                result["error"] = "unexpected redirect"
            elif response.status == 200 and CHECKS[path](response.read(2000000).decode()):
                result["ok"] = True
            else:
                result["error"] = "unexpected response"
    except HTTPError as exc:
        result["http"] = exc.code
        exc.close()
    except URLError as exc:
        result["error"] = type(exc.reason).__name__
    except (OSError, ValueError, AttributeError, ET.ParseError) as exc:
        result["error"] = type(exc).__name__
    result["ms"] = round((time.monotonic() - start) * 1000)
    return result


def counts(path, key, payload):
    rows = payload.get(key)
    result = {"endpoint": path, "first_page": len(rows) if isinstance(rows, list) else None,
              "more": payload.get("has_more")}
    if key == "records" and isinstance(rows, list):
        result["first_page_by_kind"] = {
            kind: sum(1 for record in rows if isinstance(record, dict) and record.get("kind") == kind)
            for kind in ("suppliers", "manufacturers", "buyers", "encyclopedia")
        }
    return result


def public_summary():
    # Print only public counters, no record contents or request identifiers.
    for path, key in (("/api/v1/records", "records"), ("/api/v1/sourcing", "countries"),
                      ("/api/v1/trade-statistics", "data")):
        try:
            with urlopen(Request(ORIGIN + path, headers={"User-Agent": "Fragrancepedia-Uptime/1.0"}), timeout=10) as response:
                payload = json.load(response)
                print(json.dumps(counts(path, key, payload)))
        except (OSError, ValueError, AttributeError) as exc:
            print(json.dumps({"endpoint": path, "error": type(exc).__name__, "http": getattr(exc, "code", None)}))


def main():
    failed = []
    with ThreadPoolExecutor(max_workers=2) as pool:
        for result in pool.map(check, CHECKS):
            print(json.dumps(result), flush=True)
            if not result["ok"]:
                failed.append(result["path"])
    if len(failed) < len(CHECKS):
        public_summary()
    if failed:
        time.sleep(5)
        with ThreadPoolExecutor(max_workers=2) as pool:
            retries = list(pool.map(check, failed))
        for result in retries:
            print(json.dumps(dict(result, retry=True)), flush=True)
        return int(any(not r["ok"] for r in retries))
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Check only the public site. Report endpoints independently and omit response bodies."""
import json
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

ORIGIN = "https://fragrancepedia.org"
CHECKS = {
    "/": lambda s: "fragrancepedia" in s.lower() and "<h1" in s.lower(),
    "/healthz": lambda s: json.loads(s).get("status") == "ok",
    "/robots.txt": lambda s: "OAI-SearchBot" in s,
    "/sitemap.xml": lambda s: any(node.text == ORIGIN + "/sitemap-core.xml"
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


def main():
    failed = []
    for path in CHECKS:
        result = check(path)
        print(json.dumps(result), flush=True)
        if not result["ok"]:
            failed.append(path)
    if failed:
        time.sleep(5)
        retries = [check(path) for path in failed]
        for result in retries:
            print(json.dumps(dict(result, retry=True)), flush=True)
        return int(any(not r["ok"] for r in retries))
    return 0


if __name__ == "__main__":
    sys.exit(main())

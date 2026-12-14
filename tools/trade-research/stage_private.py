#!/usr/bin/env python3
"""Operator-only query runner. Dry run by default; never approves or publishes."""
import argparse, csv, json, pathlib, subprocess, sys, time
from urllib.request import Request, urlopen

ROOT = pathlib.Path(__file__).resolve().parent
REF = "https://comtradeapi.un.org/files/v1/app/reference/Reporters.json"

def resolve(ref, iso, year):
    matches = set()
    for r in ref:
        if r.get("reporterCodeIsoAlpha3") != iso or r.get("isGroup") not in (False, 0, "false", "False"):
            continue
        if str(r.get("entryEffectiveDate") or "1900")[:4] > str(year):
            continue
        if r.get("entryExpiredDate") and str(r["entryExpiredDate"])[:4] < str(year):
            continue
        matches.add(int(r.get("reporterCode", r.get("id"))))
    if len(matches) != 1:
        raise ValueError(f"Unresolved official reporter {iso}/{year}: {matches}")
    return matches.pop()

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", type=pathlib.Path, default=pathlib.Path.cwd())
    p.add_argument("--actor", required=True)
    p.add_argument("--terms", required=True)
    p.add_argument("--limit", type=int, default=1)
    p.add_argument("--offset", type=int, default=0)
    p.add_argument("--delay", type=float, default=5)
    p.add_argument("--reporter-reference", type=pathlib.Path)
    p.add_argument("--execute", action="store_true")
    a = p.parse_args()
    if not a.actor.strip() or not a.terms.strip() or a.limit < 1 or a.offset < 0 or not 5 <= a.delay < float("inf"):
        p.error("Named operator, reviewed terms, valid range and delay >= 5s required")
    with (ROOT / "ingestion_jobs.csv").open(newline="", encoding="utf-8") as f:
        jobs = list(csv.DictReader(f))[a.offset:a.offset+a.limit]
    if not jobs:
        p.error("No jobs in selected range")
    for j in jobs:
        if j["classification"] != "H6" or j["commodity_code"] != "330290" or j["partner_code"] != "0" or j["flow"] not in ("M", "X") or j["status"] != "NOT_FETCHED":
            p.error("Unexpected manifest dimensions")
    if not a.execute:
        print(json.dumps({"status":"DRY_RUN_NO_NETWORK","jobs":jobs}, indent=2))
        return
    if not (a.repo / "data_sources.py").is_file():
        p.error("Repository data_sources.py missing")
    if a.reporter_reference:
        ref = json.loads(a.reporter_reference.read_text(encoding="utf-8"))
    else:
        with urlopen(Request(REF, headers={"User-Agent":"Fragrancepedia research operator/1.0"}), timeout=30) as r:
            ref = json.load(r)
    if isinstance(ref, dict):
        ref = ref.get("results", ref.get("data"))
    if not isinstance(ref, list):
        raise SystemExit("Unrecognized official reporter reference; stop for review")
    # Resolve all selected jobs before executing any.
    codes = [resolve(ref, j["reporter_iso"], int(j["year"])) for j in jobs]
    for i, (j, code) in enumerate(zip(jobs, codes)):
        cmd = [sys.executable, "data_sources.py", "comtrade", str(code), j["year"], j["flow"], "--classification", "H6", "--actor", a.actor, "--terms", a.terms]
        result = subprocess.run(cmd, cwd=a.repo, text=True, capture_output=True)
        print(json.dumps({"manifest_offset":a.offset+i, "reporter_iso":j["reporter_iso"], "reporter_code":code, "year":j["year"], "flow":j["flow"], "returncode":result.returncode, "stdout":result.stdout.strip(), "stderr":result.stderr.strip()}), flush=True)
        if result.returncode:
            raise SystemExit(result.returncode)
        if i+1 < len(jobs):
            time.sleep(a.delay)

if __name__ == "__main__":
    main()

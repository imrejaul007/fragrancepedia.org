"""Private UN Comtrade pilot. Preserve source responses and resolve omitted ISO labels."""
import argparse
import csv
import hashlib
import json
import re
import time
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
PLAN = ROOT / "tools/trade-research/ingestion_jobs.csv"
REFERENCE = "https://comtradeapi.un.org/files/v1/app/reference/Reporters.json"
PREVIEW = "https://comtradeapi.un.org/public/v1/preview/C/A/HS?"
SCOPE = "fragrancepedia-h6-pilot-v1"


def plan():
    groups = defaultdict(set)
    with PLAN.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            iso, year, flow = row["reporter_iso"], row["year"], row["flow"]
            if (year not in ("2023", "2024", "2025") or flow not in ("M", "X")
                    or not re.fullmatch("[A-Z]{3}", iso)
                    or (row["classification"], row["commodity_code"], row["partner_code"],
                        row["status"]) != ("H6", "330290", "0", "NOT_FETCHED")):
                raise ValueError("Invalid pilot dimensions")
            group = groups[int(year), flow]
            if iso in group:
                raise ValueError("Duplicate planned query")
            group.add(iso)
    if len(groups) != 6 or len(set.union(*groups.values())) != 83 or any(
            len(group) != 83 for group in groups.values()):
        raise ValueError("Incomplete pilot")
    return groups


def mapping(reference, year, labels):
    codes = defaultdict(set)
    for row in reference:
        iso = row.get("reporterCodeIsoAlpha3")
        if iso not in labels or row.get("isGroup") is not False:
            continue
        start = int(str(row.get("entryEffectiveDate") or 1900)[:4])
        end = int(str(row.get("entryExpiredDate") or 9999)[:4])
        if start <= year <= end:
            code = int(row["reporterCode"])
            if 0 < code <= 999:
                codes[iso].add(code)
    unknown = sorted(iso for iso in labels if len(codes[iso]) != 1)
    if unknown:
        raise ValueError(f"Unresolved official reporters {year}: {unknown}")
    result = {str(next(iter(codes[iso]))): iso for iso in sorted(labels)}
    if len(result) != len(labels):
        raise ValueError("Overlapping reporter codes")
    return result


def query(year, flow, codes):
    # Ask for the original HS edition and check H6 on each returned row.
    return PREVIEW + urlencode(dict(reporterCode=",".join(sorted(codes, key=int)),
                                    period=year, partnerCode=0, cmdCode="330290", flowCode=flow),
                              safe=",")


def amount(value):
    try:
        parsed = Decimal(str(value))
    except InvalidOperation:
        return False
    return parsed.is_finite() and parsed >= 0


def inspect_snapshot(url, bundle):
    """Return eligible copies and a complete disposition of the requested reporters."""
    if bundle.get("scope") != SCOPE:
        raise ValueError("Expected a bound pilot snapshot")
    year, flow = bundle["year"], bundle["flow"]
    labels = set(bundle["labels"])
    if not labels or not labels <= plan()[(year, flow)]:
        raise ValueError("Outside pilot scope")
    codes = mapping(bundle["reference"], year, labels)
    if query(year, flow, codes) != url:
        raise ValueError("Source URL does not match the request")
    response = bundle["response"]
    rows = response.get("data")
    if (response.get("error") or not isinstance(rows, list) or len(rows) >= 500
            or response.get("count") != len(rows)):
        raise ValueError("Failed, inconsistent or potentially truncated preview")
    results = {iso: "absent" for iso in labels}
    accepted = []
    seen = set()
    for row in rows:
        code = str(row.get("reporterCode"))
        iso = codes.get(code)
        if not iso or row.get("reporterISO") not in (None, "", iso):
            raise ValueError("Reporter mismatch")
        if (row.get("typeCode") != "C" or row.get("freqCode") != "A"
                or row.get("refYear") != year or str(row.get("period")) != str(year)
                or row.get("flowCode") != flow or str(row.get("cmdCode")) != "330290"
                or row.get("partnerCode") != 0 or row.get("partner2Code") != 0
                or row.get("customsCode") != "C00" or row.get("motCode") != 0
                or str(row.get("mosCode")) != "0"):
            raise ValueError("Unexpected trade dimensions")
        if code in seen:
            raise ValueError("Ambiguous duplicate trade rows")
        seen.add(code)
        if row.get("classificationCode") != "H6" or row.get("isOriginalClassification") is not True:
            results[iso] = "outside_native_h6"
        elif not amount(row.get("primaryValue")) or (row.get("netWgt") is not None
                                                   and not amount(row["netWgt"])):
            results[iso] = "invalid_or_missing_value"
        else:
            results[iso] = "pending_review"
            accepted.append(dict(row, reporterISO=iso))
    return accepted, results


def load_reference():
    with urlopen(Request(REFERENCE, headers={"User-Agent": "Fragrancepedia research/1.0"}),
                 timeout=30) as response:
        if response.geturl() != REFERENCE:
            raise ValueError("Unexpected reporter reference redirect")
        raw = response.read(5_000_001)
    if len(raw) > 5_000_000:
        raise ValueError("Oversized reporter reference")
    return json.loads(raw)["results"], hashlib.sha256(raw).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--execute", action="store_true")
    p.add_argument("--actor")
    p.add_argument("--terms")
    p.add_argument("--year", type=int, choices=[2023, 2024, 2025])
    p.add_argument("--flow", choices=["M", "X"])
    p.add_argument("--size", type=int, default=83, choices=range(1, 84), metavar="1..83")
    args = p.parse_args()
    batches = []
    for (year, flow), group in plan().items():
        if (args.year and year != args.year) or (args.flow and flow != args.flow):
            continue
        for start in range(0, len(group), args.size):
            batches.append((year, flow, sorted(group)[start:start+args.size]))
    print(json.dumps({"requests": len(batches), "planned": sum(len(b[2]) for b in batches),
                      "execute": args.execute}), flush=True)
    if not args.execute:
        return
    if not (args.actor or "").strip() or not (args.terms or "").strip():
        p.error("Operator identity and internal use terms required")
    from data_sources import fetch_json, snapshot
    from server import db
    with db() as c:
        if c.execute("SELECT current_database() AS name").fetchone()["name"] != "fragrancepedia":
            raise RuntimeError("Wrong database")
        if not c.execute("SELECT pg_try_advisory_lock(330290,6) AS ok").fetchone()["ok"]:
            raise RuntimeError("Another pilot import is running")
        c.commit()
        ref, digest = load_reference()
        work = [(y, f, labels, query(y, f, mapping(ref, y, labels))) for y, f, labels in batches]
        for year, flow, labels, url in work:
            time.sleep(5)
            bundle = dict(scope=SCOPE, year=year, flow=flow, labels=labels,
                          reference=[r for r in ref if r.get("reporterCodeIsoAlpha3") in labels],
                          reference_url=REFERENCE, reference_sha256=digest, response=fetch_json(url))
            _, statuses = inspect_snapshot(url, bundle)
            batch = snapshot("un-comtrade", url, bundle, args.actor, args.terms)
            print(json.dumps(dict(batch=batch, year=year, flow=flow, counts=Counter(statuses.values()))),
                  flush=True)


if __name__ == "__main__":
    main()

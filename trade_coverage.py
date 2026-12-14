"""Revalidate private snapshots. Never emit source values, terms, or operator details."""
import argparse
import json
from collections import Counter
from trade_pilot import SCOPE, inspect_snapshot, plan


def report(batches, reporter=None):
    pending = {(year, flow, label): "unfetched" for (year, flow), labels in plan().items()
               for label in labels if not reporter or reporter == label}
    if not pending:
        raise ValueError("Unknown pilot reporter")
    seen = set()
    for batch in batches:  # newest revision first
        bundle = batch["payload"]
        _, statuses = inspect_snapshot(batch["source_url"], bundle)
        for label, status in statuses.items():
            key = bundle["year"], bundle["flow"], label
            if key in pending and key not in seen:
                pending[key] = status
                seen.add(key)
    slices = []
    for year, flow in sorted(plan()):
        counts = Counter(v for (y, f, _), v in pending.items() if (y, f) == (year, flow))
        slices.append(dict(year=year, flow=flow, counts=counts))
    return {"scope": reporter or "pilot", "checks": len(pending),
            "totals": Counter(pending.values()), "slices": slices}


def main():
    from server import db
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--reporter", type=str.upper)
    args = p.parse_args()
    with db() as c:
        rows = c.execute("""SELECT source_url,payload FROM data_import_batches
            WHERE provider='un-comtrade' AND payload->>'scope'=%s
            ORDER BY retrieved_at DESC, id DESC""", (SCOPE,))
        result = report(rows, args.reporter)
    print(json.dumps(result))
    if result["totals"]["unfetched"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

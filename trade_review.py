"""Read-only private audit for the native H6 pilot. Never emit trade amounts."""
import argparse
import json
from collections import Counter
from decimal import Decimal

from trade_pilot import SCOPE, inspect_snapshot, plan


def flags(row):
    notes = []
    for name, yes, no, unknown in [
        ("isReported", None, "not_reported", "reporting_unknown"),
        ("isAggregate", "aggregate", None, "aggregation_unknown"),
        ("isNetWgtEstimated", "estimated_weight", None, "weight_estimation_unknown"),
    ]:
        state = row.get(name)
        reason = yes if state is True else no if state is False else unknown
        if reason:
            notes.append(reason)
    if row.get("netWgt") is None:
        notes.append("missing_weight")
    elif Decimal(str(row["netWgt"])) == 0:
        notes.append("zero_weight")
    if Decimal(str(row["primaryValue"])) == 0:
        notes.append("zero_value")
    return notes


def movement(previous, current):
    """Screen only adjacent years. A factor of two is a review prompt."""
    if previous["reporterCode"] != current["reporterCode"]:
        return ["reporter_changed"]
    notes = []
    for field, label in [("primaryValue", "value"), ("netWgt", "weight")]:
        if previous.get(field) is None or current.get(field) is None:
            continue
        before, after = (Decimal(str(r[field])) for r in (previous, current))
        if before == 0:
            if after:
                notes.append(label + "_from_zero")
        elif after >= 2 * before or 2 * after <= before:
            notes.append(label + "_large_change")
    return notes


def audit(batches, reporter=None, year=None, flow=None, details=False):
    # The DB supplies descending retrieval time, then descending batch id.
    # A new absence supersedes an older observation for audit purposes.
    latest = {}
    for batch in batches:
        bundle = batch["payload"]
        rows, states = inspect_snapshot(batch["source_url"], bundle)
        matched = {r["reporterISO"]: r for r in rows}
        for iso, state in states.items():
            key = (bundle["year"], bundle["flow"], iso)
            latest.setdefault(key, (state, matched.get(iso), batch["id"]))
    checks = []
    slices = []
    for (y, f), labels in sorted(plan().items()):
        if (year is not None and year != y) or (flow and flow != f):
            continue
        subset = []
        for iso in sorted(labels):
            if reporter and reporter != iso:
                continue
            state, row, batch_id = latest.get((y, f, iso), ("unfetched", None, None))
            reasons = []
            if row:
                reasons = flags(row)
                prior = latest.get((y-1, f, iso))
                if prior and prior[1]:
                    reasons.extend(movement(prior[1], row))
                elif y > 2023:
                    reasons.append("no_prior_match")
            subset.append(dict(year=y, flow=f, reporter=iso, batch=batch_id,
                               eligibility=state, flags=reasons))
        checks.extend(subset)
        slices.append(dict(year=y, flow=f, **counts(subset)))
    if not checks:
        raise ValueError("Selection outside pilot")
    result = dict(checks=len(checks), **counts(checks), slices=slices)
    if details:
        result["worklist"] = checks
    return result


def counts(cells):
    return dict(eligibility=Counter(c["eligibility"] for c in cells),
                flags=Counter(reason for c in cells for reason in c["flags"]))


def run(**options):
    from server import db
    with db() as conn:
        conn.execute("SET TRANSACTION READ ONLY")
        if conn.execute("SELECT current_database() AS name").fetchone()["name"] != "fragrancepedia":
            raise RuntimeError("Wrong database")
        batches = conn.execute("""SELECT id, source_url, payload FROM data_import_batches
            WHERE provider='un-comtrade' AND payload->>'scope'=%s
            ORDER BY retrieved_at DESC, id DESC""", (SCOPE,))
        return audit(batches, **options)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reporter", type=str.upper)
    parser.add_argument("--year", type=int, choices=(2023, 2024, 2025))
    parser.add_argument("--flow", choices=("M", "X"))
    parser.add_argument("--details", action="store_true", help="Include private batch and reporter IDs")
    result = run(**vars(parser.parse_args()))
    print(json.dumps(result))
    if result["eligibility"].get("unfetched"):
        raise SystemExit(1)

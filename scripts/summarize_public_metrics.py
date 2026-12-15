"""Summarize app JSON events from standard input without collecting search text."""
import json
import sys
from collections import Counter, defaultdict


def summarize(lines):
    requests = Counter()
    outcomes = defaultdict(Counter)
    for line in lines:
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if not isinstance(event,dict) or event.get("event") != "http":
            continue
        requests[event["status"]] += 1
        if event.get("retrieval") in ("empty","records","references"):
            outcomes[event["section"]][event["retrieval"]] += 1
    totals = {}
    for section, counts in outcomes.items():
        totals[section] = dict(counts, total=sum(counts.values()),
                               empty_fraction=round(counts["empty"]/sum(counts.values()),4))
    return {"http_status":dict(requests),"retrieval":totals}


if __name__ == "__main__":
    print(json.dumps(summarize(sys.stdin),indent=2))

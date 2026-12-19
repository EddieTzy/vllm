"""Find the scheduler completion immediately before each pair of successive text deltas."""

import gzip
import json
import statistics as st
import sys

from inspect_http import p95, series


def measure(tag):
    with gzip.open(tag + ".steps.gz", "rt") as f:
        steps = [json.loads(x) for x in f]
    raw = series(tag)
    reqs = [r for r in raw if r.get("kind") == "compete"]
    start = min(q["epoch"] for q in reqs)
    end = max(q["epoch"] + q["start"] + q["elapsed"] for q in reqs)
    sample = [(s, z) for s, z in zip(steps, steps[1:]) if start < s[-1] / 1e9 < end]
    print(tag, "joined service times for competing groups")
    for i in [0, 1, 2]:
        work = [
            (x, z)
            for x, z in sample
            if x[3] > 0 and any(k == i and e >= 8192 for _, k, e in x[5])
        ]
        after = [(z[-1] - x[-1]) / 1e6 for x, z in work]
        prec = [sum(n for _, p, n, _ in x[4]) for x, z in work]
        continuation = [sum(n for _, p, n, _ in z[4]) for x, z in work]
        if work:
            print(
                "item",
                i + 1,
                "calls",
                len(work),
                "max coupled prefill",
                max(prec),
                "median next prefill",
                st.median(continuation),
                "next return interval median P95 max",
                *(round(f(after)) for f in [st.median, p95, max]),
            )
    print(
        "largest inter-completion intervals, ms, prefill offsets and lengths, encoder sizes"
    )
    for x, z in sorted(
        sample, key=lambda pair: pair[1][-1] - pair[0][-1], reverse=True
    )[:5]:
        print(
            z[0],
            round((z[-1] - x[-1]) / 1e6),
            [(p, n) for _, p, n, _ in z[4]],
            [(k, e) for _, k, e in z[5]],
        )


for tag in sys.argv[1:]:
    measure(tag)

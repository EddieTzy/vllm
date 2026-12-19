"""Perfetto client timing trace. Each thread is one HTTP stream. No GPU timing."""

import gzip
import json
import sys

from inspect_http import series


def convert(tag):
    ev = []
    rows = [x for x in series(tag) if "ts" in x and x["kind"] != "warm"]
    t0 = min(r["epoch"] for r in rows)
    ids = {}
    for r in rows:
        k = f"{r['kind']} C{r['c']}"
        if k not in ids:
            ids[k] = len(ids) + 1
            ev.append(
                dict(ph="M", name="process_name", pid=ids[k], tid=0, args={"name": k})
            )
        pid = ids[k]
        tid = r["i"] + 1
        base = (r["epoch"] - t0) * 1000
        start = base + r["start"] * 1000
        end = start + r["elapsed"] * 1000
        at = base + r["at"] * 1000
        name = f"{tid:02d} {r['mtype']} " + ",".join(r["clips"])
        ev.append(
            dict(ph="M", name="thread_name", pid=pid, tid=tid, args={"name": name})
        )

        def span(n, t, e, cat="http"):
            ev.append(
                dict(
                    ph="X",
                    pid=pid,
                    tid=tid,
                    cat=cat,
                    name=n,
                    ts=round(t * 1000),
                    dur=max(1, round(e * 1000) - round(t * 1000)),
                )
            )

        span("dispatch wait", at, start, "client")
        span("time to first content", start, start + r["ts"][0])
        for a, b in zip(r["ts"], r["ts"][1:]):
            span(
                "gap >500ms" if b - a > 500 else "between deltas",
                start + a,
                start + b,
                "gap",
            )
        span("finish", start + r["ts"][-1], end)
    with gzip.open(f"{tag}.client.json.gz", "wt") as f:
        json.dump(dict(traceEvents=ev, displayTimeUnit="ms"), f, separators=(",", ":"))
    print(tag, len(rows), "requests", len(ev), "client events")


for tag in sys.argv[1:]:
    convert(tag)

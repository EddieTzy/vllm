"""Link client events to the actual scheduler. CPU enqueue-to-consume times include overlap."""

import csv
import gzip
import json
import statistics as st
import sys
from collections import defaultdict

from inspect_http import gap, p95, series


def inspect(tag):
    requests = [r for r in series(tag) if r.get("ts")]
    with gzip.open(tag + ".steps.gz", "rt") as f:
        steps = [json.loads(entries) for entries in f]
    match = {}
    queue = {}
    seen = defaultdict(list)
    bykey = {r["rid"]: r for r in requests}
    for j, (i, t, total, dec, pre, enc, ids, admissions, e) in enumerate(steps):
        for key, when in admissions.items():
            linked = [rid for rid in bykey if rid in key]
            assert len(linked) == 1, (key, list(bykey)[:1])
            match[key] = linked[0]
            assert when <= t < e
            queue[match[key]] = (when, t)
        for key in ids:
            seen[match[key]].append(j)
    assert set(bykey) == set(queue) == set(seen)
    print(tag, len(requests), "linked requests including warmup,", len(steps), "steps")
    joins = []
    stalls = []
    for rid, r in bykey.items():
        if r["kind"] == "warm":
            continue
        entered, first = queue[rid]
        dispatched = (r["epoch"] + r["start"]) * 1e9
        gives = seen[rid]
        prefill_only = sum(
            1
            for j in gives
            if any(
                match[key] == rid and start + n < prev
                for key, start, n, prev in steps[j][4]
            )
        )
        decode = gives[prefill_only:]
        skipped = sum(b - a - 1 for a, b in zip(decode, decode[1:]))
        fed = sum(1 for j in gives for key, _, _ in steps[j][5] if match[key] == rid)
        prefix = round((entered - dispatched) / 1e6, 3)
        queue_ms = round((first - entered) / 1e6, 3)
        overtaken = sum(
            1 for arrived, t in queue.values() if arrived > entered and t < first
        )
        label = f"{r['kind']}-c{r['c']}-{r['i']}"
        joins.append(
            dict(
                group=r["kind"],
                c=r["c"],
                kind=r["mtype"],
                i=r["i"],
                to_engine=prefix,
                wait=queue_ms,
                later_admitted=overtaken,
                encoders=fed,
                prefill_steps=prefill_only + 1,
                missed=skipped,
                ttft=r["ts"][0],
                maxgap=round(max(gap(r), default=0), 3),
            )
        )
        for a, b in zip(r["ts"], r["ts"][1:]):
            if b - a <= 500:
                continue
            lo = dispatched + a * 1e6
            hi = dispatched + b * 1e6
            hits = [(j, steps[j]) for j in gives if lo < steps[j][-1] <= hi]
            spans = [
                z
                for z in steps[max(0, gives[0] - 1) : gives[-1] + 1]
                if z[1] < hi and z[-1] > lo and z[5]
            ]
            peak = max((sum(m[2] for m in z[5]) for z in spans), default=0)
            stalls.append(
                dict(
                    label=label,
                    kind=r["mtype"],
                    duration=round(b - a, 3),
                    completed_steps=len(hits),
                    overlap_encoders=len(spans),
                    peak_embeds=peak,
                    largest_prefill=max(
                        (sum(m[2] for m in z[4]) for z in spans), default=0
                    ),
                )
            )
    for name, records in [("fairness", joins), ("stalls", stalls)]:
        if not records:
            continue
        with open(tag + "." + name + ".csv", "w") as f:
            w = csv.DictWriter(f, fieldnames=records[0].keys(), lineterminator="\n")
            w.writeheader()
            w.writerows(records)
    print(
        "misses within sampled sequence",
        sum(r["missed"] for r in joins),
        "max later admissions",
        max(r["later_admitted"] for r in joins),
    )
    for cls in ("text", "single", "double", "triple", "multi"):
        sub = [
            r
            for r in joins
            if r["group"] == "compete"
            and (
                r["kind"] == cls or cls == "multi" and r["kind"] in ("double", "triple")
            )
        ]
        print(
            cls,
            len(sub),
            "wait mean, P95 and max",
            round(st.mean(r["wait"] for r in sub), 2),
            p95([r["wait"] for r in sub]),
            max(r["wait"] for r in sub),
            "later admissions",
            sum(r["later_admitted"] for r in sub),
            "encoder computations",
            sum(r["encoders"] for r in sub),
        )
    print(
        "gaps",
        len(stalls),
        "with overlapping encoder steps",
        sum(x["peak_embeds"] > 0 for x in stalls),
        "multiple completions",
        sum(x["completed_steps"] > 1 for x in stalls),
    )
    t0 = min(r["epoch"] for r in requests if r["kind"] != "warm")
    with gzip.open(tag + ".client.json.gz", "rt") as f:
        ev = json.load(f)["traceEvents"]
    ev.append(
        dict(
            ph="M",
            name="process_name",
            pid=50,
            tid=0,
            args=dict(name="Scheduler host intervals"),
        )
    )
    for j, (i, start, tot, dec, pre, enc, ids, admitted, end) in enumerate(steps):
        t = (start / 1e9 - t0) * 1e6
        if t < 0:
            continue
        mode = "encoder" if enc else "prefill" if pre else "decode"
        ev.append(
            dict(
                ph="X",
                pid=50,
                tid=(j % 2) + 1,
                ts=round(t),
                dur=round((end - start) / 1000),
                cat=mode,
                name=f"{mode} {tot} tokens",
                args=dict(
                    decodes=dec,
                    encoder_embeds=sum(x[2] for x in enc),
                    prefill=sum(x[2] for x in pre),
                    step=i,
                ),
            )
        )
    with gzip.open(tag + ".joined.json.gz", "wt") as f:
        json.dump(dict(traceEvents=ev), f, separators=(",", ":"))


for tag in sys.argv[1:]:
    inspect(tag)

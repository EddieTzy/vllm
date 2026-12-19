import gzip
import json
import sys

from inspect_http import series

for tag in sys.argv[1:]:
    rows = [
        r
        for r in series(tag)
        if r.get("ts") and r["kind"] == "compete" and r["c"] == 16
    ]
    trace = [json.loads(line) for line in gzip.open(tag + ".steps.gz", "rt")]
    key = {
        k: r["i"]
        for i, t, n, d, p, e, ids, a, b in trace
        for k in a
        for r in rows
        if r["rid"] in k
    }
    adm = {
        key[k]: (at, t)
        for i, t, n, d, p, e, ids, a, b in trace
        for k, at in a.items()
        if k in key
    }
    first = min(x for x, y in adm.values())
    print(
        tag,
        "step   ms  ready decode    prefill(idx,base,n,total)   encoder(idx,item,embeds)  queue(time ms)",
    )
    for i, t, n, d, p, e, ids, a, b in trace:
        if t < first:
            continue
        waiting = {
            k: round((t - at) / 1e6) for k, (at, ad) in adm.items() if at <= t <= ad
        }
        if waiting or p and any(k in key for k in ids):
            print(
                i,
                round((t - first) / 1e6),
                round((b - first) / 1e6),
                d,
                [(key[k], u, v, w) for k, u, v, w in p],
                [(key[k], u, v) for k, u, v in e],
                waiting,
            )
        if max(y for x, y in adm.values()) < t:
            break

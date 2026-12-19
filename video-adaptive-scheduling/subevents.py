"""Link >500 ms text pauses to dispatches and host result processing per request."""

import csv
import gzip
import json
import sys

from inspect_http import series


def intervals(tag):
    rows = [x for x in series(tag) if x.get("ts") and x["kind"] != "warm"]
    steps = [json.loads(line) for line in gzip.open(tag + ".steps.gz", "rt")]
    ends = [step[-1] for step in steps]
    assert ends == sorted(ends)
    sent = {
        rid: [(j, i) for j, i in enumerate(steps) if rid in i[6]]
        for rid in {k for s in steps for k in s[7]}
    }
    for r in rows:
        key = next(k for k in sent if r["rid"] in k)
        for begin, end in zip(r["ts"], r["ts"][1:]):
            if end - begin <= 500:
                continue
            origin = r["epoch"] + r["start"]
            lo, hi = ((origin + t / 1000) * 1e9 for t in [begin, end])
            select = [j for j, z in sent[key] if lo < z[-1] <= hi]
            largest = (
                max(select, key=lambda j: ends[j] - ends[j - 1]) if select else None
            )
            ma = steps[largest] if largest else None
            yield dict(
                arm=tag,
                group=r["kind"],
                cap=r["c"],
                index=r["i"],
                kind=r["mtype"],
                ms=round(end - begin, 3),
                host_returns=len(select),
                max_step=ma[0] if ma else "",
                inter_return=round((ma[-1] - ends[largest - 1]) / 1e6, 3) if ma else "",
                encoder=sum(m[2] for m in ma[5]) if ma else "",
                new_prompt=sum(m[2] for m in ma[4]) if ma else "",
                host_overlap=round((ends[largest - 1] - ma[1]) / 1e6, 3) if ma else "",
            )


if __name__ == "__main__":
    out = [r for t in sys.argv[1:] for r in intervals(t)]
    w = csv.DictWriter(sys.stdout, fieldnames=out[0], lineterminator="\n")
    w.writeheader()
    w.writerows(out)

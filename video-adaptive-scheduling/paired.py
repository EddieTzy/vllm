"""Sensitivity to different output lengths. The same-answer subset is selected post hoc."""

import csv
import math
import statistics as stats
import sys

from inspect_http import gap, series


def keyed(tag):
    return {
        (r["kind"], r["c"], r["i"]): r
        for r in series(tag)
        if r.get("kind") and r["kind"] != "warm"
    }


def count(v):
    return sum(x > 500 for x in gap(v))


def compare(a, b):
    left = keyed(a)
    right = keyed(b)
    assert left.keys() == right.keys()
    pairs = [(r, right[k]) for k, r in left.items()]
    for name in ("all", "compete", "multi", "text", "large", "mix"):
        rows = [
            p
            for p in pairs
            if name == "all"
            or p[0]["kind"] == name
            or p[0]["kind"] == "compete"
            and (p[0]["mtype"] == name or name == "multi" and len(p[0]["clips"]) > 1)
        ]
        for subset in ["all", "same_answer", "within_10pct"]:
            chosen = [
                (x, y)
                for (x, y) in rows
                if subset == "all"
                or (
                    x["answer"] == y["answer"]
                    if subset == "same_answer"
                    else abs(
                        x["usage"]["completion_tokens"]
                        - y["usage"]["completion_tokens"]
                    )
                    <= x["usage"]["completion_tokens"] * 0.1
                )
            ]
            if not chosen:
                continue
            data = dict(base=a, trial=b, group=name, subset=subset, n=len(chosen))
            for field in (
                "gaps",
                "affected",
                "gt1s",
                "gaps_per_1k",
                "median_first",
                "p95max",
                "meanhttp",
                "out",
            ):
                for i, arm in enumerate(["base", "trial"]):
                    rs = [p[i] for p in chosen]
                    worst = sorted(max(gap(r), default=0) for r in rs)
                    events = sum(count(r) for r in rs)
                    out = sum(r["usage"]["completion_tokens"] for r in rs)
                    data[arm + "_" + field] = dict(
                        gaps=events,
                        affected=sum(v > 500 for v in worst),
                        gt1s=sum(v > 1000 for v in worst),
                        gaps_per_1k=round(1000 * events / out, 2),
                        median_first=round(stats.median(r["ts"][0] for r in rs)),
                        p95max=round(worst[math.ceil(0.95 * len(rs)) - 1]),
                        meanhttp=round(1000 * stats.mean(r["elapsed"] for r in rs)),
                        out=out,
                    )[field]
            yield data


def main(args):
    assert len(args) % 2 == 0
    all_rows = [entry for x, y in zip(args[::2], args[1::2]) for entry in compare(x, y)]
    writer = csv.DictWriter(
        sys.stdout, fieldnames=all_rows[0].keys(), lineterminator="\n"
    )
    writer.writeheader()
    writer.writerows(all_rows)


if __name__ == "__main__":
    main(sys.argv[1:])

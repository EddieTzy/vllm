"""Validate same arrival plan, then aggregate request-level streaming and queue tails."""

import csv
import json
import math
import statistics as st
import sys
from pathlib import Path


def p95(v):
    return sorted(v)[math.ceil(0.95 * len(v)) - 1]


def series(t):
    return [json.loads(x) for x in Path(f"{t}.jsonl").read_text().splitlines()]


def gap(r):
    return [b - a for a, b in zip(r["ts"], r["ts"][1:])]


def summary(tag, group, c, part, rs, wall):
    assert rs
    g = [max(gap(r), default=0) for r in rs]
    t = [r["ts"][0] for r in rs]
    e = [r["elapsed"] * 1000 for r in rs]
    a = [(r["start"] - r["at"]) * 1000 for r in rs]
    aq = [qt + f for qt, f in zip(a, t)]
    ae = [qt + f for qt, f in zip(a, e)]
    n = sum(r["usage"]["completion_tokens"] for r in rs)
    return dict(
        arm=tag,
        work=group,
        c=c,
        sub=part,
        n=len(rs),
        rps=round(len(rs) / wall, 5) if wall else "",
        tps=round(n / wall, 4) if wall else "",
        tokens=n,
        limited=sum(r["stop"] == "length" for r in rs),
        ttft=round(st.mean(t)),
        p95first=round(p95(t)),
        maxfirst=round(max(t)),
        http=round(st.mean(e)),
        p95http=round(p95(e)),
        arrival_first=round(st.mean(aq)),
        p95arrival_first=round(p95(aq)),
        arrival_end=round(st.mean(ae)),
        p95arrival_end=round(p95(ae)),
        affected=sum(v > 500 for v in g),
        events=sum(sum(d > 500 for d in gap(r)) for r in rs),
        ge1000=sum(v > 1000 for v in g),
        above250=sum(v > 250 for v in g),
        p95maxgap=round(p95(g), 2),
        maxgap=round(max(g), 2),
    )


def main(arms):
    ref = {}
    data = []
    plan = json.loads(Path("traffic.json").read_text())
    for tag in arms:
        lines = series(tag)
        assert len(lines) == sum(len(g["requests"]) + 1 for g in plan)
        identical = 0
        content = 0
        for g in plan:
            kind = g["kind"]
            cap = g["c"]
            (group,) = [r for r in lines if r.get("group") == kind and r["c"] == cap]
            assert (
                group["ok"] == group["n"] == len(g["requests"]) and group["peak"] <= cap
            )
            rs = sorted(
                [r for r in lines if r.get("kind") == kind and r["c"] == cap],
                key=lambda r: r["i"],
            )
            for i, (r, q) in enumerate(zip(rs, g["requests"], strict=True)):
                assert (
                    r["i"] == i
                    and not r["error"]
                    and r["at"] == q["at"]
                    and r["clips"] == q["clips"]
                    and r["mtype"] == q["type"]
                )
                assert (
                    r["stop"] in ["length", "stop"]
                    and r["ts"]
                    and r["ts"] == sorted(r["ts"])
                )
                assert 0 < r["usage"]["completion_tokens"] <= q["limit"]
                if kind == "warm":
                    continue
                key = (kind, cap, i)
                prior = ref.setdefault(key, r)
                assert prior["usage"]["prompt_tokens"] == r["usage"]["prompt_tokens"], (
                    tag,
                    key,
                )
                identical += int(r["answer"] == prior["answer"])
                content += 1
            if kind == "warm":
                continue
            data.append(summary(tag, kind, cap, "all", rs, group["wall"]))
            if kind == "compete":
                for part in ("text", "single", "double", "triple", "multi"):
                    sub = [
                        r
                        for r in rs
                        if r["mtype"] == part
                        or (part == "multi" and len(r["clips"]) >= 2)
                    ]
                    data.append(summary(tag, kind, cap, part, sub, 0))
        print(tag, "matching completions vs", arms[0], identical, "/", content)
    f = Path("http.csv").open("w")
    w = csv.DictWriter(f, fieldnames=data[0].keys(), lineterminator="\n")
    w.writeheader()
    w.writerows(data)
    f.close()
    for row in data:
        if row["sub"] == "all":
            print(
                " ".join(
                    str(row[k])
                    for k in (
                        "arm",
                        "work",
                        "c",
                        "n",
                        "rps",
                        "tps",
                        "ttft",
                        "p95first",
                        "http",
                        "p95http",
                        "arrival_end",
                        "affected",
                        "events",
                        "maxgap",
                    )
                )
            )


if __name__ == "__main__":
    main(sys.argv[1:])

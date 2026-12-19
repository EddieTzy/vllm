import json
import math
import sys
from collections import defaultdict


def pct(a, p=0.95):
    return sorted(a)[math.ceil(len(a) * p) - 1] if a else 0


def rows(path):
    return [json.loads(x) for x in open(path) if x.startswith("{")]


def summarize(path):
    allrows = rows(path)
    grouped = defaultdict(list)
    defaultdict(list)
    for x in allrows:
        grouped[(x["budget"], x["kind"], x["arm"])].append(x)
    print(
        "budget kind arm runs total_ticks misses enc_with_decode prefill_p95 prefill_max adjacent_enc | text_wait_p95 text_FIRST_p95 text_max | multi_wait_p95 multi_FIRST_p95 multi_max | later_admit_max later_output_max"
    )
    for (b, k, a), entries in sorted(
        grouped.items(), key=lambda x: (x[0][0], x[0][1], x[0][2])
    ):
        if k == "one":
            continue
        reqs = [r for x in entries for r in x["requests"]]
        enc = [e[2] for x in entries for e in x["enc"] if e[1] > 0]
        adjacent = sum(
            f[0] == e[0] + 1 and e[1] > 0
            for x in entries
            for e, f in zip(x["enc"], x["enc"][1:])
        )

        def overtakes(name):
            return max(
                sum(
                    r["arrival"] > row["arrival"] and r[name] < row[name]
                    for r in x["requests"]
                )
                for x in entries
                for row in x["requests"]
            )

        def times(g):
            q = [r for r in reqs if r["group"] == g]
            if not q:
                return "- - -"
            steps = [r["first"] - r["arrival"] for r in q]
            return f"{pct([r['admit'] - r['arrival'] for r in q])} {pct(steps)} {max(steps)}"

        print(
            b,
            k,
            a,
            len(entries),
            sum(x["ticks"] for x in entries),
            sum(len(x["miss"]) for x in entries),
            len(enc),
            pct(enc),
            max(enc, default=0),
            adjacent,
            "|",
            times("text"),
            "|",
            times("multi"),
            "|",
            overtakes("admit"),
            overtakes("first"),
        )
    for x in allrows:
        if x["kind"] == "one" and x["budget"] == 8192:
            print(x["arm"], x["enc"])


if __name__ == "__main__":
    summarize(sys.argv[1])

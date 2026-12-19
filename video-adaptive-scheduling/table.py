"""Cross-check request identity and measure scheduling progress and overtakes."""

import sys
from collections import defaultdict

from analyze import pct, rows


def counts(batch):
    found = []
    for x in batch:
        for r in x["requests"]:
            found.append(
                sum(
                    q["arrival"] > r["arrival"] and q["admit"] < r["admit"]
                    for q in x["requests"]
                )
            )
    return sum(i > 0 for i in found), max(found)


def report(source):
    test = rows(source)
    rolled = defaultdict(list)
    for d in test:
        rolled[(d["budget"], d["kind"], d["arm"])].append(d)
    print(
        "| Budget | Rate | Policy | Samples | Skipped decode steps¹ | Later admissions² | Maximum | Text P95 | Single P95 | Multi P95 | Multi max |"
    )
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for (budget, kind, arm), batch in sorted(
        rolled.items(),
        key=lambda x: (x[0][0], x[0][1], ["base", "7", "11", "12"].index(x[0][2])),
    ):
        expected = rolled[(budget, kind, "base")]
        assert len(batch) == len(expected) == 2
        for a, b in zip(expected, batch, strict=True):
            assert (a["seed"], a["depth"]) == (b["seed"], b["depth"])
            for left, right in zip(a["requests"], b["requests"], strict=True):
                for k in ("i", "idx", "group", "arrival", "output"):
                    assert left[k] == right[k]
                assert (
                    right["arrival"]
                    <= right["admit"]
                    <= right["first"]
                    <= right["done"]
                )

        def delay(name):
            return [
                r["first"] - r["arrival"]
                for x in batch
                for r in x["requests"]
                if r["group"] == name
            ]

        skipped = sum(len(m[1]) for x in batch for m in x["miss"])
        overtaken, peak = counts(batch)
        n = sum(len(x["requests"]) for x in batch)
        print(
            f"| {budget} | {kind} | {arm} | {n} | {skipped} | {overtaken} | {peak} | {pct(delay('text'))} | {pct(delay('single'))} | {pct(delay('multi'))} | {max(delay('multi'))} |"
        )
    print(
        "\n¹ Sum of eligible decoder rows left out, per tick. ² Number of requests overtaken at least once by strictly later arrivals. Delay is arrival to first sampling dispatch in scheduler ticks. Each row combines two arrival seeds and includes a long text anchor in sample counts only. The rate is arrivals per tick."
    )
    assert len(test) == 96


if __name__ == "__main__":
    report(sys.argv[1])

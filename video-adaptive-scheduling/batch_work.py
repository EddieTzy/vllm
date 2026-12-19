"""Compare scaled workloads by age and test for costly batches on native decodes."""

import sys

from analyze import pct, rows


def report(tag):
    raw = rows(tag)
    n = "base" if tag == "base" else tag.removeprefix("test").removesuffix(".out")
    for b in [2048, 4096, 8192, 16384]:
        rows_b = [
            r
            for r in raw
            if r["budget"] == b and r["kind"] == "mixed" and r["arm"] == "paced"
        ]
        if len(rows_b) != 3:
            raise AssertionError(tag)
        pairs = [e for x in rows_b for e in x["enc"] if e[1] and e[3] >= 8192]
        together = [e[2] for e in pairs]
        large = [e[2] for e in pairs if e[3] >= 12288]
        print(
            n,
            b,
            len(pairs),
            pct(together),
            max(together, default=0),
            len(large),
            max(large, default=0),
        )


print("policy budget steps_ge8192 coupled_p95 coupled_max steps_ge12288 coupled_max")
for path in sys.argv[1:]:
    report(path)

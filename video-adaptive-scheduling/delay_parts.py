"""Mean time to first text, partitioned per response without adding quantiles."""

import csv
from collections import defaultdict
from statistics import mean

rows = defaultdict(list)
with open("queue_details.csv") as f:
    for x in csv.DictReader(f):
        for subset in [
            "all",
            x["kind"],
            *(
                [x["group"] if x["group"] in ("text", "single") else "multi"]
                if x["kind"] == "compete"
                else []
            ),
        ]:
            rows[subset, x["tag"]].append(x)
print("# Mean time to first text in milliseconds\n")
print(
    "The frontend ends at engine admission to the waiting queue. Wait runs from there to first scheduling. The last stage includes running the model, obtaining a nonempty text response, and delivering it to the local HTTP client. All three components are averaged over the same responses. The client concurrency semaphore precedes these intervals. Timings use local monotonic clocks.\n"
)
print(
    "| Group | Arm | N | Frontend | Wait | Scheduled to first text | HTTP to first text |"
)
print("|---|---|---|---|---|---|---|")
for s in ("all", "large", "mix", "compete", "text", "single", "multi"):
    for (kind, tag), lst in rows.items():
        if s != kind:
            continue
        vals = [
            mean(float(r[v]) for r in lst)
            for v in ("ms_frontend", "ms_admit", "ms_admit_to_text", "ms_first")
        ]
        assert abs(sum(vals[:3]) - vals[3]) < 0.01
        print(
            f"| {s} | {tag} | {len(lst)} | "
            + " | ".join(f"{x:.1f}" for x in vals)
            + " |"
        )

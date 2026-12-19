"""Impact of the cutoff on sums of excess inter-event time."""

import math
import sys

from inspect_http import gap, series

print("# Gap threshold sensitivity\n")
print(
    "Each cell under a threshold gives the event count and seconds beyond the threshold per 1,000 output tokens. For a gap d and threshold T, excess is max(d − T, 0). This captures both frequency and severity. Times overlap across requests and do not measure total GPU busy time. Gap P99 pools all inter-event intervals. First text is excluded.\n"
)
print(
    "| Group | Arm | Responses | Events¹ | Output tokens | P99 gap (ms) | 100 ms | 200 ms | 250 ms | 300 ms | 400 ms | 500 ms |"
)
print("|" + "---|" * 12)
for g in ("all", "compete", "text", "single", "multi", "large", "mix"):
    for arm in sys.argv[1:]:
        samples = [
            r
            for r in series(arm)
            if r.get("ts")
            and r["kind"] != "warm"
            and (
                g == "all"
                or r["kind"] == g
                or r["kind"] == "compete"
                and (r["mtype"] == g or g == "multi" and len(r["clips"]) > 1)
            )
        ]
        intervals = sorted(d for r in samples for d in gap(r))
        tokens = sum(r["usage"]["completion_tokens"] for r in samples)
        res = []
        for limit in (100, 200, 250, 300, 400, 500):
            excess = [x - limit for x in intervals if x > limit]
            res.append(f"{len(excess)} / {sum(excess) / tokens:.2f}")
        print(
            f"| {g} | {arm} | {len(samples)} | {len(intervals)} | {tokens} | {intervals[math.ceil(len(intervals) * 0.99) - 1]:.1f} | "
            + " | ".join(res)
            + " |"
        )
print(
    "\n¹ Events are pairs of consecutive nonempty HTTP text deltas. Text, single and multi are subgroups of the 104 competing requests."
)

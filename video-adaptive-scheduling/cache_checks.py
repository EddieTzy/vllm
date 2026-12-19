"""Verify admission order, encoder calls and progress on warm prefixes."""

import sys
from collections import Counter

from analyze import pct, rows

print("# Warm-prefix CPU checks\n")
print(
    "Each policy gets 27 runs per pattern and 216 video admissions per pattern. Wait columns are measured in scheduling ticks. Passed counts requests with at least one strictly later arrival dispatched earlier. The last column counts entire trials matching stock on all 16 scored admissions and encoder work, including the item IDs and dispatch ticks. Eight additional active text streams per trial are checked for missed decode steps.\n"
)
print(
    "| Cases | Policy | Video P95 | Video max | Passed | Worst pass count | Text P95 | Encoder items | Matched trials |"
)
print("|---|---|---|---|---|---|---|---|---|")
for name in sys.argv[1:]:
    data = rows(name)
    assert Counter(r["arm"] for r in data) == dict.fromkeys(
        ["base", "7", "8", "9", "10", "11", "12"], 27
    )

    def by(arm):
        return {
            (r["depth"], r["layout"], r["offset"]): r for r in data if r["arm"] == arm
        }

    base = by("base")
    assert len(base) == 27
    for arm in ("base", "7", "8", "9", "10", "11", "12"):
        trials = by(arm)
        assert trials.keys() == base.keys()
        assert all(
            r["skipped"] == 0 and len(r["queued"]) == 16 for r in trials.values()
        )
        identical = sum(
            all(t[k] == base[key][k] for k in ("queued", "encoders", "skipped"))
            for key, t in trials.items()
        )
        if arm in ("11", "12"):
            assert identical == 27
        counts = sum(len(enc) for t in trials.values() for _, enc in t["encoders"])
        video = [
            (start - at, n)
            for x in trials.values()
            for i, at, start, n in x["queued"]
            if i < 8
        ]
        text = [
            start - at
            for x in trials.values()
            for i, at, start, n in x["queued"]
            if i >= 8
        ]
        waits, late = zip(*video)
        assert len(waits) == len(text) == 216
        print(
            f"| {name.split('.')[0]} | {arm} | {pct(waits)} | {max(waits)} | {sum(n > 0 for n in late)} | {max(late)} | {pct(text)} | {counts} | {identical} |"
        )

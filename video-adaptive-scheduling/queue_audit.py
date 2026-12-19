"""Decompose engine queue time from observed scheduling decisions. Times in ms."""

import bisect
import csv
import gzip
import json
import sys

from inspect_http import p95, series


def load(tag):
    clients = {r["rid"]: r for r in series(tag) if "rid" in r}
    records = [json.loads(line) for line in gzip.open(tag + ".steps.gz", "rt")]
    events = {
        rid: (arrival, idx)
        for idx, record in enumerate(records)
        for rid, arrival in record[7].items()
    }
    assert len(clients) == len(events) == 229
    labels = {
        key: next(v for rid, v in clients.items() if rid in key) for key in events
    }
    times = [row[1] for row in records]
    assert times == sorted(times)
    rows = []
    for key, (arrival, idx) in events.items():
        r = labels[key]
        if r["kind"] == "warm":
            continue
        birth = bisect.bisect_left(times, arrival)
        peers = sorted(
            labels[k]["i"] for k, (t, j) in events.items() if t > arrival and j < idx
        )
        assert birth <= idx
        start = (r["epoch"] + r["start"]) * 1e9
        front = (arrival - start) / 1e6
        first_step = (times[birth] - arrival) / 1e6
        deferred = (times[idx] - times[birth]) / 1e6
        wait = (times[idx] - arrival) / 1e6
        assert abs(first_step + deferred - wait) < 0.0001
        later = r["ts"][0] - front - wait
        assert later >= 0
        rows.append(
            dict(
                tag=tag,
                kind=r["kind"],
                c=r["c"],
                item=r["i"],
                group=r["mtype"],
                ms_frontend=round(front, 3),
                ms_admit=round(wait, 3),
                ms_to_observed_step=round(first_step, 3),
                ms_pending=round(deferred, 3),
                ms_admit_to_text=round(later, 3),
                ms_first=r["ts"][0],
                skipped_admissions=idx - birth,
                passed_by=len(peers),
                peer_ids=" ".join(map(str, peers)),
                first_step=records[birth][0],
                admitted=records[idx][0],
            )
        )
    assert len(rows) == 225
    return rows


if __name__ == "__main__":
    rows = []
    for tag in sys.argv[1:]:
        rows += load(tag)
    w = csv.DictWriter(
        open("queue_details.csv", "w"), fieldnames=list(rows[0]), lineterminator="\n"
    )
    w.writeheader()
    w.writerows(rows)
    print("# First scheduling decision by input class\n")
    print(
        "The 104 competing prompts include text, one video and multiple videos. Wait is host add-request to first nonempty dispatch of that request. Delayed counts requests that waited through at least one recorded nonempty batch. Passed counts requests where a strictly later engine arrival was scheduled strictly earlier. The three time columns before TTFT describe the same request at the reported admission P95. They are not independent quantiles.\n"
    )
    print(
        "| Arm | Group | N | Delayed | Passed | Max passed by | Admission P95 ms | Case (C, index) | Frontend ms | Wait ms | After admission ms | TTFT ms |"
    )
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for typ in ("all", "text", "single", "multi", "double", "triple"):
        for tag in sys.argv[1:]:
            z = [
                r
                for r in rows
                if r["kind"] == "compete"
                and r["tag"] == tag
                and (
                    typ == "all"
                    or r["group"] == typ
                    or typ == "multi"
                    and r["group"] in ["double", "triple"]
                )
            ]
            limit = p95([r["ms_admit"] for r in z])
            r = next(r for r in z if r["ms_admit"] == limit)
            print(
                f"| {tag} | {typ} | {len(z)} | {sum(x['skipped_admissions'] > 0 for x in z)} | {sum(x['passed_by'] > 0 for x in z)} | {max(x['passed_by'] for x in z)} | {limit:.1f} | C{r['c']}, {r['item']} | {r['ms_frontend']:.1f} | {r['ms_admit']:.1f} | {r['ms_admit_to_text']:.1f} | {r['ms_first']:.1f} |"
            )

"""Derive queue and output metrics across complete HTTP groups, using group wall time."""

import csv
import sys

from inspect_http import gap, p95, series, summary


def select(tag):
    lines = series(tag)
    wait = list(csv.DictReader(open(tag + ".fairness.csv")))
    plan = [
        (k, c)
        for k, c in (
            ("large", 16),
            ("compete", 4),
            ("compete", 8),
            ("compete", 16),
            ("mix", 4),
            ("mix", 8),
            ("mix", 16),
        )
    ]
    q = {(r["group"], int(r["c"]), int(r["i"])): r for r in wait}
    assert len(q) == len(wait) == 225
    cases = plan + [("compete", 0), ("mix", 0), ("all", 0)]
    for group, c in cases:

        def cond(k, n):
            return (group == "all" and k != "warm" or group == k) and (not c or n == c)

        wall = sum(
            a["wall"] for a in lines if "group" in a and cond(a["group"], a["c"])
        )
        samples = [r for r in lines if r.get("ts") and cond(r["kind"], r["c"])]
        qrows = [q[r["kind"], r["c"], r["i"]] for r in samples]
        s = summary(tag, group, c, "all", samples, wall)
        s["intervals250"] = sum(d > 250 for r in samples for d in gap(r))
        s["intervals1000"] = sum(d > 1000 for r in samples for d in gap(r))
        s["wall"] = round(wall, 4)
        s["p95admit"] = round(p95([float(x["wait"]) for x in qrows]), 1)
        s["passed"] = sum(int(x["later_admitted"]) > 0 for x in qrows)
        s["missed"] = sum(int(x["missed"]) for x in qrows)
        s["p95front"] = round(p95([float(x["to_engine"]) for x in qrows]), 1)
        for what in ["single", "multi", "text"]:
            subset = [
                x
                for x in qrows
                if x["kind"] == what
                or what == "multi"
                and x["kind"] in ["double", "triple"]
            ]
            s["p95wait_" + what] = (
                round(p95([float(x["wait"]) for x in subset]), 3) if subset else ""
            )
        yield s


if __name__ == "__main__":
    stats = [r for tag in sys.argv[1:] for r in select(tag)]
    with open("streaming_queue.csv", "w") as f:
        out = csv.DictWriter(f, fieldnames=stats[0].keys(), lineterminator="\n")
        out.writeheader()
        out.writerows(stats)
    print("# Throughput, admission and long gaps\n")
    print(
        "Latency and gap durations are in ms. The three gap counts use strictly greater than. Pauses exclude time before the first text. Per-request maximum gap P95 counts each request once. The aggregate pools group wall times, including group drains. HTTP duration and first text start at dispatch. The arrival metric includes time blocked by the client semaphore. Admission is measured inside the engine.\n"
    )
    print(
        "| Load | Arm | N | req/s | tok/s | >250 | >500 | >1000 | Affected >500 | P95 max gap | Admission P95 | Mean first | P95 first | Mean HTTP | P95 HTTP | Arrival to end |"
    )
    print("|" + "---|" * 16)
    for g, c in sorted(set((r["work"], r["c"]) for r in stats)):
        for r in stats:
            if (g, c) != (r["work"], r["c"]):
                continue
            print(
                f"| {g} {('C' + str(c)) if c else ''} | {r['arm']} | {r['n']} | {r['rps']:.4f} | {r['tps']:.1f} | {r['intervals250']} | {r['events']} | {r['intervals1000']} | {r['affected']} | {r['p95maxgap']:.1f} | {r['p95admit']} | {r['ttft']} | {r['p95first']} | {r['http']} | {r['p95http']} | {r['arrival_end']} |"
            )

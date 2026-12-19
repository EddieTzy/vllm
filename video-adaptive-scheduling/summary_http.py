import sys

from inspect_http import series, summary


def labels(r):
    return (r["kind"], r["c"], r["i"])


def select(t):
    raw = series(t)
    return {labels(r): r for r in raw if r.get("kind") not in ("warm", None)}


def by_workload(tags):
    d = {tag: select(tag) for tag in tags}
    use = next(iter(d.values()))
    print(
        "| Load | Arm | N | req/s | tok/s | Mean first | P95 first | Mean HTTP | Arrival to end | >500ms requests | Gaps | Longest |"
    )
    print("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for g in [r for r in series(tags[0]) if "group" in r and r["group"] != "warm"]:
        for tag in tags:
            (m,) = [
                r
                for r in series(tag)
                if r.get("group") == g["group"] and g["c"] == r["c"]
            ]
            rs = [
                r
                for r in d[tag].values()
                if r["kind"] == m["group"] and r["c"] == m["c"]
            ]
            x = summary(tag, m["group"], m["c"], "all", rs, m["wall"])
            print(
                f"| {m['group']} C{m['c']} | {tag} | {len(rs)} | {x['rps']:.3f} | {x['tps']:.1f} | {x['ttft']} | {x['p95first']} | {x['http']} | {x['arrival_end']} | {x['affected']} | {x['events']} | {x['maxgap']:.1f} |"
            )
    print("\n### Competition between request types\n")
    print(
        "Pooled across the three mixed-modality groups. Admission delay at the client is included in arrival-to-first and arrival-to-end. HTTP timing starts at dispatch. Different clients can be admitted into the engine in a different order due to video preprocessing.\n"
    )
    print(
        "| Request type | Arm | N | Output tokens | First | P95 first | Worst first | P95 arrival to first | Mean HTTP | P95 HTTP | Mean arrival to end | >500ms requests | Gaps | Longest |"
    )
    print("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for part in ["text", "single", "double", "triple", "multi", "all"]:
        for tag in tags:
            rs = [
                r
                for r in d[tag].values()
                if r["kind"] == "compete"
                and (
                    r["mtype"] == part
                    or part == "all"
                    or part == "multi"
                    and len(r["clips"]) >= 2
                )
            ]
            x = summary(tag, "compete", 0, part, rs, 0)
            print(
                f"| {part} | {tag} | {len(rs)} | {x['tokens']} | {x['ttft']} | {x['p95first']} | {x['maxfirst']} | {x['p95arrival_first']} | {x['http']} | {x['p95http']} | {x['arrival_end']} | {x['affected']} | {x['events']} | {x['maxgap']:.1f} |"
            )
    print("\n### Total by arm\n")
    print(
        "Summed wall time includes group drains. All groups use the same input sequence and caps. There is no claim of identical generated text.\n"
    )
    print(
        "| Arm | Requests | Wall s | req/s | tok/s | Identical responses vs first arm | Gaps | Affected | >1 s requests | P95 max gap | Longest |"
    )
    print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for tag in tags:
        wall = sum(
            g["wall"] for g in series(tag) if "group" in g and g["group"] != "warm"
        )
        rs = list(d[tag].values())
        x = summary(tag, "all", 0, "all", rs, wall)
        print(
            f"| {tag} | {len(rs)} | {wall:.1f} | {x['rps']:.3f} | {x['tps']:.1f} | {sum(use[k]['answer'] == r['answer'] for k, r in d[tag].items())} | {x['events']} | {x['affected']} | {x['ge1000']} | {x['p95maxgap']} | {x['maxgap']} |"
        )


if __name__ == "__main__":
    print(
        "# Qwen3-VL HTTP measurements\n\nLatencies and gaps are in milliseconds. A gap is the interval between two consecutive nonempty text events in a stream. The threshold excludes the first text wait. P95 uses the nearest rank.\n"
    )
    by_workload(sys.argv[1:])

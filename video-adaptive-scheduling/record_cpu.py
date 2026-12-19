import sys

from analyze import pct, rows


def digest(source):
    entries = rows(source)
    for e in sorted(set((t["budget"], t["depth"], t["arm"]) for t in entries)):
        block, depth, variant = e
        match = [
            t
            for t in entries
            if (t["budget"], t["depth"], t["arm"]) == e and t["kind"] == "mixed"
        ]
        allq = [r for t in match for r in t["requests"]]

        def waits(kind):
            return pct([r["first"] - r["arrival"] for r in allq if r["group"] == kind])

        enc = [k for t in match for k in t["enc"] if k[1] and k[3] >= block // 2]
        skip = sum(len(m[1]) for x in match for m in x["miss"])
        print(
            f"| {variant} | {block} | {depth} | {sum(r['ticks'] for r in match)} | {len(enc)} | {pct([r[2] for r in enc])} | {skip} | {waits('text')} | {waits('single')} | {waits('multi')} |"
        )


print("# CPU scheduling replay\n")
print(
    "Real scheduler, synthetic sampling. These counts measure steps and cannot be translated to milliseconds. Each row combines three runs of the mixed scenario with 97 requests per run. A heavy step here includes at least one eligible decode and encoder work equivalent to at least half the configured step token budget. This cutoff is used only for reporting. Each skipped decoder counts once for each scheduling tick it misses. First token means the first sampling *dispatch*, before any result or network delay.\n"
)
for src in sys.argv[1:]:
    print("## " + src + "\n")
    print(
        "| Arm | Token budget | FIFO depth | Total ticks | Heavy steps | P95 prefill on heavy steps | Misses | Text P95 to first | Single P95 to first | Multi P95 to first |"
    )
    print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    digest(src)
    if src != sys.argv[-1]:
        print()

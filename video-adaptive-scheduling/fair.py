import csv
import statistics as st
import sys

from inspect_http import p95


def stats(v):
    return " | ".join(f"{f(v):,.1f}" for f in (st.mean, p95, max))


print("# Queue and progress checks\n")
print(
    "All values in milliseconds except counts. The first group covers all 225 requests per arm. Subgroups below it cover the 104 competing requests. The frontend interval includes HTTP processing, media fetch, decoding, prompt preparation, and handoff to the engine. Engine admission wait covers add_request to the first nonempty scheduling decision. It excludes the client concurrency semaphore. A later admission is counted only if a strictly later engine arrival is scheduled strictly earlier. A missed step is a scheduling decision for other work between successive sampling dispatches for the same response. Simultaneous work and asynchronous copies can overlap. This is a host timeline, not a measure of individual GPU kernel durations.\n"
)
print(
    "| Type | Arm | N | Frontend avg | P95 | Max | Admission avg | P95 | Max | Max later admissions | Missed steps |"
)
print("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
for key in ("all", "compete", "text", "single", "double", "triple", "multi"):
    for tag in sys.argv[1:]:
        allrows = list(csv.DictReader(open(tag + ".fairness.csv")))
        sub = [
            x
            for x in allrows
            if key == "all"
            or x["group"] == "compete"
            and (
                key == "compete"
                or x["kind"] == key
                or key == "multi"
                and x["kind"] in ["double", "triple"]
            )
        ]
        front = stats([float(x["to_engine"]) for x in sub])
        admission = stats([float(x["wait"]) for x in sub])
        late = max(int(x["later_admitted"]) for x in sub)
        missed = sum(int(x["missed"]) for x in sub)
        print(
            f"| {key} | {tag} | {len(sub)} | {front} | {admission} | {late} | {missed} |"
        )

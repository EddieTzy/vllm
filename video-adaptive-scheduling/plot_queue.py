"""Make one SVG from the paired HTTP results without external packages."""

import csv
import sys
import xml.etree.ElementTree as ET
from html import escape
from pathlib import Path

keys = sys.argv[1:] or ["Z50", "X70", "Z51", "X110", "X120"]
arms = {
    "X70": "Earlier pacing",
    "X110": "Queue guard",
    "X120": "Guard + slack",
    "Z51": "Stock, new run",
    "Z50": "Stock, prior run",
}
colors = {
    "Z50": "#8598b0",
    "Z51": "#52677c",
    "X70": "#ad7731",
    "X110": "#00796d",
    "X120": "#4556a4",
}
rows = list(csv.DictReader(open("streaming_queue.csv")))


def get(t, work="compete", cap=0):
    return next(
        x for x in rows if x["arm"] == t and x["work"] == work and int(x["c"]) == cap
    )


svg = [
    '<svg width="1150" height="746" viewBox="0 0 1150 746" xmlns="http://www.w3.org/2000/svg"><rect x="0" y="0" width="1150" height="746" fill="white"/>',
    '<g font-family="DejaVu Sans, sans-serif" fill="#223954">',
]


def text(x, y, s, size=14, bold=False, anchor="start", color="#223954"):
    svg.append(
        f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{700 if bold else 400}" fill="{color}" text-anchor="{anchor}">{escape(s)}</text>'
    )


def rect(x, y, w, h, col, r=2):
    svg.append(
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{col}"/>'
    )


text(32, 44, "Streaming continuity and queue fairness", 28, True)
text(
    32,
    75,
    "Qwen3-VL-8B on RTX PRO 6000   •   104 competing requests at C4, C8 and C16   •   Shared-memory transport B",
    16,
)
text(32, 122, "Scheduling policy", 15, True)
for j, (field, title, fmt) in enumerate(
    [
        ("affected", "Streams with a gap >500 ms", ",.0f"),
        ("p95wait_single", "Single-video wait P95 (ms)", ",.0f"),
        ("p95wait_multi", "Multi-video wait P95 (ms)", ",.0f"),
    ]
):
    left = 232 + j * 299
    text(left, 122, title, 15, True)
    scale = max(float(get(t)[field]) for t in keys)
    for i, t in enumerate(keys):
        y = 160 + 45 * i
        if j == 0:
            rect(34, y - 10, 10, 10, colors[t])
            text(54, y, arms[t], 15, True)
        x = float(get(t)[field])
        rect(left, y - 13, 206, 15, "#eff3f6")
        rect(left, y - 13, round(x * 206 / max(1, scale), 2), 15, colors[t])
        text(left + 268, y, format(x, fmt), 15, True, "end", colors[t])
rect(30, 374, 1086, 1, "#d2dce4")
text(32, 412, "First text, completion and gap severity", 20, True)
text(32, 448, "Run", 14, True)
fields = [
    ("rps", "Req/s", ".3f"),
    ("ttft", "First", ",.0f"),
    ("p95first", "P95 first", ",.0f"),
    ("http", "Mean HTTP", ",.0f"),
    ("events", ">500 ms", ",.0f"),
    ("intervals250", ">250 ms", ",.0f"),
    ("maxgap", "Max gap", ",.0f"),
]
for j, (_, label, _) in enumerate(fields):
    text(315 + 131 * j, 448, label, 14, True, "end")
for i, t in enumerate(keys):
    y = 483 + 38 * i
    if i % 2 == 0:
        rect(28, y - 25, 1088, 34, "#f4f7fa")
    text(35, y, t, 14, True, color=colors[t])
    text(93, y, arms[t], 13)
    for j, (field, label, fmt) in enumerate(fields):
        text(315 + 131 * j, y, format(float(get(t)[field]), fmt), 15, False, "end")
text(
    32,
    680,
    "Wait covers engine arrival to first scheduling. First and HTTP start at dispatch. All durations are in milliseconds.",
    14,
)
text(
    32,
    704,
    "Gap counts use consecutive nonempty text events. The first text wait is excluded. The same pause may affect several streams.",
    14,
)
text(
    32,
    727,
    "Each row is a single service launch. Distinct controls show run-to-run variation. Sample sizes include 26 single and 39 multi-video prompts.",
    13,
)
Path("queue-comparison.svg").write_text("".join(svg + ["</g></svg>"]))
ET.parse("queue-comparison.svg")

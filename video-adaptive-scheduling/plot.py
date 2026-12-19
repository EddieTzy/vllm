"""Small-multiple plot of workloads under matched instrumentation."""

import sys
from pathlib import Path

from inspect_http import gap, series


def groups(t):
    rr = series(t)
    groups = []
    for mode, cap in [
        ("large", 16),
        ("compete", 4),
        ("compete", 8),
        ("compete", 16),
        ("mix", 4),
        ("mix", 8),
        ("mix", 16),
    ]:
        reqs = [r for r in rr if r.get("kind") == mode and r["c"] == cap]
        (done,) = [r for r in rr if r.get("group") == mode and r["c"] == cap]
        count = sum(max(gap(r), default=0) > 500 for r in reqs)
        groups.append((count, len(reqs), len(reqs) / done["wall"]))
    return groups


offset = 0
svg = [
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 1090" width="1100" height="1090" font-family="Arial, sans-serif"><rect width="1100" height="1090" fill="#fff"/>'
]


def text(x, y, label, size=15, c="#20354a", w="normal", anchor="start"):
    svg.append(
        f'<text x="{x}" y="{y + offset}" font-size="{size}" fill="{c}" font-weight="{w}" text-anchor="{anchor}">{label}</text>'
    )


def line(x, y, x2, y2, c, width=1):
    svg.append(
        f'<line x1="{x}" x2="{x2}" y1="{y + offset}" y2="{y2 + offset}" stroke="{c}" stroke-width="{width}"/>'
    )


def dot(x, y, r, c):
    svg.append(f'<circle cx="{x}" cy="{y + offset}" r="{r}" fill="{c}"/>')


stock = "#8394a5"
cand = "#006c65"
text(28, 40, "Qwen3-VL   /   Streaming gaps and throughput", 26, w="bold")
text(
    28,
    70,
    "Each panel compares the same transport, arrival trace and recording mode. Request counts appear beside the dots.",
    16,
)
dot(36, 98, 6, stock)
text(53, 103, "Upstream scheduling with shared memory")
dot(440, 98, 6, cand)
text(458, 103, "Candidate with shared memory")
names = [
    "Fresh large C16",
    "Competing C4",
    "Competing C8",
    "Competing C16",
    "Single clip mix C4",
    "Single clip mix C8",
    "Single clip mix C16",
]
for i, n in enumerate(names):
    y = 218 + 51 * i
    line(25, y + 24, 1070, y + 24, "#e7ecef")
    text(28, y + 5, n, w="bold" if "Competing" in n else "normal")
for panel, (a, b) in enumerate(zip(sys.argv[1::2], sys.argv[2::2])):
    base, trial = groups(a), groups(b)
    offset = (panel // 2) * 462
    if panel == 2:
        for i, n in enumerate(names):
            y = 218 + 51 * i
            line(25, y + 24, 1070, y + 24, "#e7ecef")
            text(28, y + 5, n, w="bold" if "Competing" in n else "normal")
    left = 205 + 440 * (panel % 2)
    text(left, 139, f"Candidate {panel + 1}     {a} → {b}", 19, w="bold")
    text(left, 162, "Streams with a gap over 500 ms", 13)
    text(left + 335, 162, "Req/s change", 13, anchor="middle")
    for label, where in [("0%", 0), ("50%", 0.5), ("100%", 1)]:
        line(left + 196 * where, 194, left + 196 * where, 547, "#d9e2e8")
        text(left + 196 * where, 186, label, 12, anchor="middle")
    for i, ((u, n, v), (w, m, h)) in enumerate(zip(base, trial)):
        assert n == m
        y = 218 + 51 * i
        x0 = left + 196 * u / n
        x1 = left + 196 * w / n
        line(x0, y - 4, x1, y + 4, "#8cabbd", 2)
        dot(x0, y - 4, 5, stock)
        dot(x1, y + 4, 5, cand)
        text(left + 216, y + 5, f"{u} → {w}", 15)
        change = (h / v - 1) * 100
        text(
            left + 335,
            y + 5,
            f"{change:+.1f}%",
            16,
            ("#a23929" if change < 0 else cand),
            "bold",
            "middle",
        )
text(
    28,
    580,
    "Competing groups contain text, single-video and multi-video prompts. The same clip can appear in more than one group.",
    14,
)
text(
    28,
    601,
    "One launch per configuration. Observed percentages are per run and exclude the first text wait.",
    14,
)
Path("comparison.svg").write_text("".join(svg + ["</svg>"]))

"""Hold out new video combinations and include text-only arrivals. No model output replay."""

import json
import random
from pathlib import Path

r = random.Random(719625)
w = json.loads(Path("holdout.json").read_text())
groups = w[:2]
meta = {
    line.split()[0]: int(line.split()[4])
    for line in Path("meta.txt").read_text().splitlines()
}
small = [name for name, b in meta.items() if b < 32 * 1024**2]
large = [name for name, b in meta.items() if 32 * 1024**2 <= b <= 715827880]
texts = [
    "请给我讲一下地球四季形成的原因和南北半球季节相反的原因。",
    "Why do we see rainbows? Explain it in a couple of sentences.",
    "Compare a binary tree and a linked list. Give an example of each.",
    "How can I tell if an avocado is ripe?",
    "简述大语言模型推理中的 prefill 和 decode。",
    "给我一个适合两个人的家常晚餐菜单和简单步骤。",
    "How do I maintain a bicycle in a rainy climate?",
    "Why does tea taste bitter after steeping too long?",
]
questions = [
    "Compare the videos in order, explaining the main action in each.",
    "每段视频里分别有什么？按顺序描述主要动作和场景。",
    "Which of these videos has the most movement? Cite specific details.",
    "找出这几段视频之间最明显的差异，分别说明。",
    "What changes between these clips? Give each one an informative title.",
    "What is similar about the scenes across the videos?",
]
for c, n, rate in [(4, 24, 4), (8, 32, 7), (16, 48, 12)]:
    rows = []
    t = 0.0
    sizes = [0, 0, 0, 1, 1, 2, 2, 3] * (n // 8)
    r.shuffle(sizes)
    for m in sizes:
        if rows:
            t += r.expovariate(rate)
        while True:
            if m == 0:
                clips = []
            elif m == 1:
                clips = [r.choice(small if r.random() < 0.5 else large)]
            else:
                clips = r.sample(large, 1) + r.sample(small + large, m - 1)
                r.shuffle(clips)
            if sum(meta[f] for f in clips) <= 715827880:
                break
        q = r.choice(
            texts
            if not clips
            else questions
            if m > 1
            else [i["question"] for i in w[1]["requests"]]
        )
        if m == 0 and r.random() < 0.45:
            q += " " + r.choice(texts)
        rows.append(
            dict(
                clips=clips,
                question=q,
                at=round(t, 6),
                limit=r.choice([256, 320, 384, 448, 512]),
            )
        )
    groups.append(dict(kind="compete", c=c, requests=rows, rate=rate))
groups += w[2:]
for g in groups:
    for x in g["requests"]:
        if "clip" in x:
            x["clips"] = [x.pop("clip")]
        x["type"] = ["text", "single", "double", "triple"][len(x["clips"])]
Path("traffic.json").write_text(json.dumps(groups, ensure_ascii=False, indent=1))

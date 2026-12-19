import gzip
import json
import sys
import xml.etree.ElementTree as ET
from hashlib import sha256
from pathlib import Path

orig = "9a9dd328c0118def68e4da08216796d3f0da2f2f116b9b1e4a21987e41fca3b2"
model = "8ff92e5da1760d548eccbfc89b251274b2cf766a036ff31cca83475a8a88c1e0"
transport = "958e2c3b09d5931f63079aa610300c17dd6bd1ed0de9d89a2afae5de1a6958c2"
for tag in sys.argv[1:]:
    h = {
        Path(file).name: digest
        for digest, file in [
            line.split() for line in Path(tag + ".sha").read_text().splitlines()
        ]
    }
    assert (
        h["qwen3_vl.py"] == model
        and h["scheduler.py"] == orig
        and h["final.py"] == transport
    )
    for k, v in h.items():
        if k in ("qwen3_vl.py", "final.py", "scheduler.py"):
            continue
        assert sha256(Path(k).read_bytes()).hexdigest() == v, (tag, k)
    with gzip.open(tag + ".client.json.gz") as f:
        assert len(json.load(f)["traceEvents"]) > 1000
    if tag.startswith(("X", "Z")):
        with gzip.open(tag + ".joined.json.gz") as f:
            assert len(json.load(f)["traceEvents"]) > 1000
    print(tag, "module digests and trace files verified")
if Path("comparison.svg").exists():
    ET.parse("comparison.svg")

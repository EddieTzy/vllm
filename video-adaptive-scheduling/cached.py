"""Warm up full prefix hits, then evict their encoder cache with other clips."""

import json
import sys
from importlib import import_module

import torch

import replay7 as core
from edges7 import run
from replay7 import create_scheduler, get_request_block_hasher, make, sha256


def replay(variant, depth):
    cls = (
        None
        if variant == "base"
        else getattr(
            import_module("pacing" + variant),
            "PacedSync" if depth == 1 else "PacedAsync",
        )
    )
    core.hash_blocks = get_request_block_hasher(64, sha256)
    s = create_scheduler(
        model="/study/model",
        max_model_len=65536,
        block_size=64,
        enable_prefix_caching=True,
        max_num_batched_tokens=8192,
        num_blocks=8192,
        max_num_seqs=32,
        async_scheduling=depth > 1,
        scheduler_cls=cls,
    )
    layouts = [
        [3, 7, 8, 0, 6, 1, 11, 2],
        [8, 3, 7, 1, 6, 9, 2, 11],
        [7, 8, 3, 0, 1, 2, 6, 4],
    ]
    for j, layout in enumerate(layouts):
        for offset in [0, 1, 2]:
            start = 100 + (j * 3 + offset) * 50

            def video(i, t=0):
                return make(start + i, layout[i], 0, 10, t)

            for i in range(len(layout)):
                run(s, [video(i)], delay=depth)
            run(s, [make(start + 35, 4, 0, 3, 0)], delay=depth)
            anchor = [make(start + 16 + k, None, 32, 50, 0) for k in range(8)]
            inputs = anchor + [
                video(i, 1 + (i // 2) * offset) for i in range(len(layout))
            ]
            inputs.extend([make(start + 24 + k, None, 32, 14, 2 + k) for k in range(8)])
            tr = run(s, inputs, delay=depth)

            def rid(x):
                return int(x) - start

            # Every video has the same cached prompt as in its warm-up.
            assert all(
                sum(a.get(str(start + i), 0) for a, _ in tr) <= 64 + 10
                for i in range(len(layout))
            )
            rows = []
            for r in inputs[len(anchor) :]:
                admit = next(t for t, (a, e) in enumerate(tr) if r.request_id in a)
                arrivals = {
                    x.request_id for x in inputs if x.arrival_time > r.arrival_time
                }
                later = {k for a, e in tr[:admit] for k in a if k in arrivals}
                rows.append([rid(r.request_id), int(r.arrival_time), admit, len(later)])
            skipped = sum(r.request_id not in a for a, e in tr[:50] for r in anchor)
            print(
                json.dumps(
                    dict(
                        arm=variant,
                        depth=depth,
                        layout=j,
                        offset=offset,
                        skipped=skipped,
                        queued=rows,
                        encoders=[
                            [
                                t,
                                [
                                    [rid(k), i, spec.get_num_encoder_embeds(i)]
                                    for k, idx in e.items()
                                    for i in idx
                                    for spec in inputs
                                    if spec.request_id == k
                                ],
                            ]
                            for t, (a, e) in enumerate(tr)
                            if e
                        ],
                    )
                ),
                flush=True,
            )


if __name__ == "__main__":
    assert not torch.cuda.is_available()
    for depth in (1, 2, 3):
        for v in sys.argv[1:]:
            replay(v, depth)
    assert not torch.cuda.is_initialized()

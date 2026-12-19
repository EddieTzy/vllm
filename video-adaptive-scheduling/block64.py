"""Test candidate 2 with the KV block size observed on the server."""

import json

import torch

import replay5
from replay5 import (
    PacedAsync,
    create_scheduler,
    get_request_block_hasher,
    scenario,
    sha256,
)

replay5.hash_blocks = get_request_block_hasher(64, sha256)
assert not torch.cuda.is_available()
for arm in ("base", "paced"):
    s = create_scheduler(
        model="/study/model",
        max_model_len=65536,
        block_size=64,
        max_num_batched_tokens=8192,
        num_blocks=8192,
        max_num_seqs=16,
        async_scheduling=True,
        scheduler_cls=PacedAsync if arm == "paced" else None,
    )
    for kind in ("one", "text", "rush", "mixed"):
        for seed in range(3) if kind in ("rush", "mixed") else [0]:
            print(
                json.dumps(
                    scenario(s, seed, kind, 2, 8192, arm), separators=(",", ":")
                ),
                flush=True,
            )
assert not torch.cuda.is_initialized()

"""Step-based holdout with a fixed async queue, fresh clip IDs and variable lengths."""

import json
import random
import sys
from importlib import import_module

import torch

import replay7 as replay


def arrivals(seed, load):
    rnd = random.Random(seed)
    yield 0, None, 31, 850
    time = 1.0
    for j in range(64):
        idx = rnd.choice([None, None, None, 6, 7, 8, 0, 1, 2, 3, 4, 5, 9, 10, 11])
        yield int(time), idx, rnd.randint(5, 355), rnd.randint(9, 113)
        time += rnd.expovariate(float(load))


make = replay.make


def independent(i, idx, n, limit, at):
    r = make(i, idx, n, limit, at)
    for item in r.mm_features or []:
        item.identifier = str(i) + "-" + item.identifier
    return r


if __name__ == "__main__":
    assert not torch.cuda.is_available()
    replay.hash_blocks = replay.get_request_block_hasher(64, replay.sha256)
    replay.make = independent
    replay.plan = arrivals
    for budget in (2048, 4096, 8192, 16384):
        for arm in sys.argv[1:]:
            cls = None if arm == "base" else import_module("pacing" + arm).PacedAsync
            s = replay.create_scheduler(
                model="/study/model",
                max_model_len=65536,
                block_size=64,
                max_num_batched_tokens=budget,
                num_blocks=16384,
                max_num_seqs=32,
                async_scheduling=True,
                scheduler_cls=cls,
            )
            for load in ["0.08", "0.3", "1.0"]:
                for seed in (22457, 99341):
                    row = replay.scenario(s, seed, load, 2, budget, arm)
                    print(json.dumps(row, separators=(",", ":")), flush=True)
    assert not torch.cuda.is_initialized()

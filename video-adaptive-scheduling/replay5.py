"""Exercise vLLM's real scheduler with measured MM windows and synthetic completions."""

import json
import random
from collections import defaultdict, deque

import torch
from tests.v1.core.utils import create_scheduler
from vllm.multimodal.inputs import (
    MultiModalFeatureSpec,
    MultiModalKwargsItem,
    PlaceholderRange,
)
from vllm.sampling_params import SamplingParams
from vllm.utils.hashing import sha256
from vllm.v1.core.kv_cache_utils import get_request_block_hasher, init_none_hash
from vllm.v1.outputs import ModelRunnerOutput
from vllm.v1.request import Request

from pacing5 import PacedAsync, PacedSync

init_none_hash(sha256)
hash_blocks = get_request_block_hasher(16, sha256)
examples = [json.loads(x) for x in open("windows.jsonl") if x.startswith("{")]
assert len(examples) == 12


def make(i, idx, length, limit, arrival, priority=0):
    data = examples[idx] if idx is not None else dict(n=length, items=[])
    items = []
    for f, h, offset, n, count, ranges in data["items"]:
        mask = torch.zeros(n, dtype=torch.bool)
        for a, b in ranges:
            mask[a - offset : b + 1 - offset] = True
        pos = PlaceholderRange(offset, n, mask)
        assert pos.get_num_embeds() == count
        items.append(
            MultiModalFeatureSpec(
                data=MultiModalKwargsItem.dummy(),
                mm_position=pos,
                identifier=h,
                modality="video",
            )
        )
    params = SamplingParams(ignore_eos=True, max_tokens=limit)
    params.update_from_generation_config({}, 50256)
    return Request(
        request_id=str(i),
        prompt_token_ids=[(i + 1) * 3] * data["n"],
        sampling_params=params,
        pooling_params=None,
        arrival_time=float(arrival),
        priority=priority,
        mm_features=items,
        block_hasher=hash_blocks,
    )


def plan(seed, kind):
    r = random.Random(seed)
    yield 0, None, 41, 280
    if kind == "one":
        yield 1, 4, 0, 12
        yield 2, 3, 0, 22
        yield 3, 1, 0, 20
        return
    t = 1
    for i in range(96):
        if kind == "text":
            idx = None
        elif kind == "rush":
            idx = 4 if i % 13 == 0 else (3 if i % 13 == 1 else None)
        else:
            idx = r.choice(
                [None, None, None, None, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]
            )
        nt = r.randint(5, 133)
        limit = r.randint(8, 71)
        yield int(t), idx, nt, limit
        t += r.expovariate(0.56 if kind != "rush" else 1.45)


def scenario(s, seed, kind, depth, budget, arm):
    rows = list(plan(seed, kind))
    arrivals = defaultdict(list)
    reqs = {}
    groups = {}
    first = {}
    admit = {}
    done = {}
    enc = []
    miss = []
    gaps = defaultdict(list)
    inflight = deque()
    for i, (at, idx, n, limit) in enumerate(rows):
        reqs[str(i)] = make(i, idx, n, limit, at)
        groups[str(i)] = (
            "anchor"
            if i == 0
            else "text"
            if idx is None
            else "multi"
            if len(examples[idx]["items"]) > 1
            else "single"
        )
        arrivals[at].append(str(i))
    for t in range(5000):
        for rid in arrivals[t]:
            s.add_request(reqs[rid])
        dec = {
            r.request_id
            for r in s.running
            if not r.is_prefill_chunk
            and r.num_computed_tokens < r.num_prompt_tokens + r.max_tokens - 1
        }
        pre = {rid: r.num_computed_tokens for rid, r in reqs.items()}
        out = s.schedule()
        tok = out.num_scheduled_tokens
        assert sum(tok.values()) == out.total_num_scheduled_tokens <= budget
        assert all(n > 0 for n in tok.values())
        if dec.difference(tok):
            miss.append((t, sorted(dec.difference(tok))))
        emit = []
        for rid, n in tok.items():
            r = reqs[rid]
            admit.setdefault(rid, t)
            assert r.num_computed_tokens == pre[rid] + n, (
                rid,
                pre[rid],
                n,
                r.num_computed_tokens,
            )
            if not r.is_prefill_chunk:
                first.setdefault(rid, t)
                gaps[rid].append(t)
                emit.append([123])
            else:
                emit.append([])
        if out.scheduled_encoder_inputs:
            charged = sum(
                reqs[rid].get_num_encoder_embeds(i)
                for rid, ids in out.scheduled_encoder_inputs.items()
                for i in ids
            )
            enc.append(
                [
                    t,
                    len(dec),
                    sum(n for k, n in tok.items() if k not in dec),
                    charged,
                    out.scheduled_encoder_inputs,
                ]
            )
        if tok:
            inflight.append(
                (
                    out,
                    ModelRunnerOutput(
                        req_ids=list(tok),
                        sampled_token_ids=emit,
                        logprobs=None,
                        prompt_logprobs_dict={},
                        pooler_output=[],
                    ),
                )
            )
        if inflight and (len(inflight) >= depth or not tok):
            a, b = inflight.popleft()
            s.update_from_output(a, b)
            for rid in a.num_scheduled_tokens:
                if reqs[rid].is_finished():
                    done.setdefault(rid, t)
        if len(done) == len(reqs) and not inflight:
            break
        assert (
            tok
            or inflight
            or arrivals[t + 1]
            or not s.get_num_unfinished_requests()
            or len(done) > 0
        ), (t, arm)
    assert len(done) == len(reqs) and not s.get_num_unfinished_requests(), (
        arm,
        kind,
        budget,
        t,
        len(done),
        set(reqs) - set(done),
    )
    assert all(r.num_output_tokens == r.max_tokens for r in reqs.values())
    assert all(
        not s.encoder_cache_manager.get_cached_input_ids(r) for r in reqs.values()
    )
    return dict(
        arm=arm,
        budget=budget,
        kind=kind,
        seed=seed,
        depth=depth,
        ticks=t + 1,
        miss=miss,
        enc=enc,
        requests=[
            dict(
                i=i,
                group=groups[str(i)],
                idx=idx,
                arrival=a,
                admit=admit[str(i)],
                first=first[str(i)],
                done=done[str(i)],
                output=limit,
            )
            for i, (a, idx, n, limit) in enumerate(rows)
        ],
    )


def main():
    assert not torch.cuda.is_available()
    for depth, budget in [(2, 8192), (1, 4096), (2, 2048), (3, 16384)]:
        for arm in ("base", "paced"):
            cls = (PacedSync if depth == 1 else PacedAsync) if arm == "paced" else None
            s = create_scheduler(
                model="/study/model",
                max_model_len=65536,
                max_num_batched_tokens=budget,
                num_blocks=32768,
                max_num_seqs=16,
                async_scheduling=depth > 1,
                scheduler_cls=cls,
            )
            if cls:
                assert s.enabled
            for kind in ("one", "text", "rush", "mixed"):
                for seed in range(3) if kind in ("rush", "mixed") else [0]:
                    row = scenario(s, seed, kind, depth, budget, arm)
                    print(json.dumps(row, separators=(",", ":")), flush=True)
    assert not torch.cuda.is_initialized()


if __name__ == "__main__":
    main()

"""CPU-level integration tests. Real scheduler/cache, synthetic sampling."""

from collections import deque

import torch
from vllm.v1.request import RequestStatus

from replay import ModelRunnerOutput, PacedAsync, PacedSync, create_scheduler, make


def engine(cls=PacedAsync, **cfg):
    return create_scheduler(
        model="/study/model",
        max_model_len=65536,
        max_num_batched_tokens=65536
        if not cfg.get("enable_chunked_prefill", True)
        else 16384
        if cfg.get("disable_chunked_mm_input")
        else 8192,
        num_blocks=20000,
        max_num_seqs=16,
        async_scheduling=cls != PacedSync,
        scheduler_cls=cls,
        **cfg,
    )


def run(s, reqs, delay=2, abort=False):
    q = deque()
    trace = []
    for t in range(2000):
        for r in reqs:
            if r.arrival_time == t:
                s.add_request(r)
        o = s.schedule()
        ids = list(o.num_scheduled_tokens)
        trace.append((dict(o.num_scheduled_tokens), dict(o.scheduled_encoder_inputs)))
        if ids:
            outputs = [[114] if not s.requests[k].is_prefill_chunk else [] for k in ids]
            q.append(
                (
                    o,
                    ModelRunnerOutput(
                        req_ids=ids,
                        sampled_token_ids=outputs,
                        logprobs=None,
                        prompt_logprobs_dict={},
                        pooler_output=[],
                    ),
                )
            )
        if abort and t == 1:
            assert o.scheduled_encoder_inputs
            s.finish_requests("1", RequestStatus.FINISHED_ABORTED)
        if q and (len(q) >= delay or not ids):
            s.update_from_output(*q.popleft())
        if all(r.is_finished() for r in reqs) and not q:
            break
    assert t < 1999 and not s.get_num_unfinished_requests()
    assert all(not s.encoder_cache_manager.get_cached_input_ids(r) for r in reqs)
    assert all(
        r.num_output_tokens == r.max_tokens
        for r in reqs
        if not abort or r.request_id != "1"
    )
    if hasattr(s, "inflight"):
        assert not s.inflight and not s.outstanding and not s.drain
    return trace


def multi():
    return [
        make(0, None, 20, 35, 0),
        make(1, 4, 0, 15, 1),
        make(2, 1, 0, 14, 2),
        make(3, None, 15, 20, 3),
    ]


def main():
    assert not torch.cuda.is_available()
    s = engine()
    for abort in [True, False]:
        t = run(s, multi(), abort=abort)
        if not abort:
            got = [i for _, enc in t for i in enc.get("1", [])]
            assert got == [0, 1, 2], got
        print(
            "PASS",
            "abort with in-flight encoder" if abort else "retry and all three items",
        )
    s = engine()
    t = run(s, [make(0, None, 20, 54, 0), make(1, 3, 0, 20, 1)])
    assert [i for _, enc in t for i in enc.get("1", [])] == [0]
    print("PASS duplicate input cache reuse")
    s = engine(enable_prefix_caching=True)
    a = run(s, multi())
    b = run(s, multi())

    def count(t):
        return sum(sum(c.values()) for c, e in t)

    assert count(b) < count(a), (count(a), count(b))
    print("PASS repeated prefix", count(a), count(b))
    for config in [
        dict(long_prefill_token_threshold=1800),
        dict(disable_chunked_mm_input=True),
        dict(enable_chunked_prefill=False),
    ]:
        a = engine(None, **config)
        b = engine(PacedAsync, **config)
        assert not b.enabled

        def reqs():
            return [
                make(0, None, 34, 19, 0),
                make(1, 5, 0, 7, 1),
                make(2, 6, 0, 10, 1),
            ]

        assert run(a, reqs()) == run(b, reqs())
        print("PASS fallback", config)
    for kind in ("fcfs", "priority"):
        a = engine(None, scheduling_policy=kind)
        b = engine(scheduling_policy=kind)
        for s in (a, b):
            t = run(s, [make(1, 6, 0, 5, 0, 2), make(2, 6, 0, 8, 0, 0)])
            assert list(t[0][0])[0] == ("1" if kind == "fcfs" else "2")
        print("PASS ordering", kind)
    for depth, cls in [(1, PacedSync), (2, PacedAsync), (3, PacedAsync)]:
        s = engine(cls)
        t = run(
            s,
            [make(0, None, 21, 360, 0), make(1, 4, 0, 19, 1)]
            + [make(i, 6 if i % 3 == 0 else None, 22, 9, i) for i in range(2, 202)],
            delay=depth,
        )
        first = max(i for i, (_, e) in enumerate(t) if "1" in e)
        assert first < 201 and all("0" in tok for tok, _ in t[:360])
        print(
            "PASS continuous queue, last of three items admitted at",
            first,
            "before arrivals ended, depth",
            depth,
        )
    assert not torch.cuda.is_initialized()


if __name__ == "__main__":
    main()

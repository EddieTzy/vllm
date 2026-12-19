# Scheduling fairness study

This extends the [first four policies](README.md). File suffixes are experiment IDs. The [earlier candidate 4](pacing7.py) is policy 7 here. The evaluation uses vLLM commit [3af0e73](https://github.com/vllm-project/vllm/commit/3af0e73ca639945b7541d63de41e4beb8b889eb8) and the same wheel, overrides, model, and OpenCV transport B as the previous diagnostic arms. A comparison against upstream main at f943c94721223f4f11613370a8c01f832943f471 showed no changes to the scheduler, encoder cache manager, Qwen3-VL implementation or OpenCV module.

## Why queueing increased

See the [original C16 queue](prior-queue.log) and the [per-request decomposition](queue_details.csv). Index values are zero based within a group. In X70, single-video request 11 entered the engine just before step 4109. At step 4112, request 10 consumed 10,992 new embeddings. Policy 7 required a later decode to complete before another large vision workload could proceed. At dispatch 4114 the result for step 4113 was still outstanding. Request 11 needed 11,200 embeddings, although prefix reuse left only 21 new language positions. A smaller first video of later request 17 could fit. It used 320 embeddings, then its second video used 12,096 at step 4115. Its prefill continued through step 4117. Request 11 finally started at step 4118 after 1,784 ms. Request 16 waited 2,316 ms.

This reconstruction uses host dispatch and result timestamps. It identifies an ordering permitted by the policy. The timing also includes work from earlier requests, differences in client arrivals at the engine and the effects of cache pressure. The trace does not assign a causal delay in milliseconds to any one policy check.

## Interventions

1. [8](pacing8.py) removes the completion gate from 7. It keeps the earlier per-batch charge. This isolates the gate on warm prefixes. The main replay outputs from 7 and 8 were identical.
2. [9](pacing9.py) combines the costs of uncached encoder work, per-token language computation and causal attention in one window. This improved progress at small token budgets. The scheduler could now pass over a waiting video to admit cheaper new requests.
3. [10](pacing10.py) ends new admissions for the current step when the additional pacing rule prevents the next prefill. A blanket stop can forgo cache reuse even when the ordinary encoder budget would have rejected the item anyway.
4. [11](pacing11.py) preserves ordinary planner behavior when the item's cost exceeds the actual remaining encoder budget. This restored the exact measured dispatch and encoder sequences on both warm-prefix tests.
5. [12](pacing12.py) adds capacity in proportion to the fraction of waiting requests among waiting and decoding requests. The extra allowance decays to zero as new encoder work reaches half the encoder budget.

For 9–12 let E be the encoder work budget, p the length of a cached or processed prefix, n the new chunk length, and M the total uncached encoder rows in a step. The base constraint is

    E × M + sum(n × (2E + 2p + n + 1)) ≤ E²

The linear cost and twice the number of causal token pairs are proxies. Across the batch, the planner still enforces the original hard token and cache limits. An indivisible item has a progress allowance of one KV block of prompt tokens in total, even if that exceeds the estimate. In policy 12 the right side is increased by

    floor(free decoder rows × waiting / (waiting + decodes)) × max(0, E − 2M)

None of these formulas estimates a time guarantee. They do not use output quality, response length, device names, modality names, a fixed time interval or a fixed number of skipped steps. Full attention, single-device async generation, and this particular model are the focus. The extension uses private scheduler hooks. A production implementation would have to handle scheduler and cache state changes in the planner, including preemption and failure paths.

## CPU evidence

The CPU tests use real vLLM scheduler and cache objects. Sampling is synthetic. One scheduling tick may cost substantially more than another, so never convert a tick count into milliseconds or throughput.

- The [main replay](fairness-cpu.md) contains 32 scenarios and 2,732 requests per policy, 820 with multiple videos. It includes a text-only control and sudden bursts. [Checks](fairness-assertions.txt) validate pairing, draining, and scheduling behavior. The token budgets and FIFO depths vary together here. See also the [heavy step counts](coupled-work.log).
- [Cache replay](warm-queues.md) uses a 64-token KV block, 8,192 scheduled tokens and depths 1, 2 and 3. Both [patterns](cached.py) and [bursts](burst.py) warm prompt prefixes and perturb the encoder cache before requests arrive. Each has three video layouts and three arrival spacings. Identical prefix cache hits can still require an entire vision encoder pass. The 54 trials per policy include 432 video requests, 432 text requests, and 432 additional active streams. Warm-up calls are excluded. These cases isolate the interaction between cached positions, admission and indivisible vision work.
- The [alternate arrivals](alternate-loads.md) exercise a constant two-result queue, 64-token blocks and three rates with new seeds. They include a 32-stream limit and independent item IDs across requests. Each tested policy has 1,560 requests. The arrival pattern is exponential in scheduler ticks. Only service measurements use wall-clock arrival times.
- The 12 edge checks include cancellation, cache cleanup and reuse, multi-item prompts, configuration fallbacks, queue order and progress during a stream of arrivals. See [11](edges11.txt) and [12](edges12.txt). Passing these finite tests cannot prove fairness under endless traffic.

## Reproduction

Use the [original staging and container instructions](README.md). From the study directory in the test image, run `bash reproduce_cpu` with the same test modules on PYTHONPATH. The recorded CPU drivers used copies of the earlier replay and edge scripts that differed only by scheduler import. The reproduction helper binds these imports before running the unchanged tests. No CUDA model is loaded for those checks. With raw outputs present, `bash local_fair_checks` regenerates their reports.

For HTTP, use the same files at the same paths described in the original study, including the traffic manifest, client and OpenCV handler. Launch with `bash q3vl-profile/adaptive/run11 X110 Z51` and then `bash q3vl-profile/adaptive/run12 X120` from the parent directory. Use clean run names or an empty output directory. Each arm starts its own server, runs four warm-ups and 225 measured prompts and then shuts down. The CPU controls for the last candidate ran during startup intervals. Compress the raw steps with gzip. Use `bash local_http_checks` in this directory to regenerate all tables and the new Perfetto views from the raw files.

The same [randomized traffic](traffic.json) is replayed for direct comparison. The client bounds simultaneous requests and keeps variable lengths and response limits. Media uses real local files. This does not exercise remote storage, Internet latency or WAN packet loss. All runs use one RTX PRO 6000. Each policy was run once on the service in this round. A shared host, variable model outputs, and small group sizes can affect tail metrics. The response hashes support descriptive comparisons only. This study does not measure answer quality.

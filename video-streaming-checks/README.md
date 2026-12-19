# Qwen3-VL streaming stalls and OpenCV frame transport

[Detailed results](tables.md) • [Group-level CSV summary](metrics.csv) • [OpenCV patch](transport.patch) • [Review](safety-check.md) • [Working PR text, unpublished upstream](PR-draft.md)

![Response gap distribution by workload](distribution.svg)

## What is being compared

This follows [the Poisson runs](../poisson-video) and [the original C4 profile](../frame-streaming). vLLM base `cde8b75cbcdb2f8b434468b9b739845c24c6863a`. Qwen3-VL-8B-Instruct BF16, one NVIDIA RTX PRO 6000 Blackwell 96 GiB, CPython 3.13.18. The wheel at a6768a2ac plus the sparse MLA source update covers the intervening runtime changes up to cde8b75. The decoder, scheduler and video tests were identical between those upstream revisions. See per-launch module digests in the version files. The scripts use the stock scheduling arguments, cache policy, video processing defaults and generation context limit. The service listens on loopback and reads local file URLs. Network upload and storage fetch times are excluded.

The transfer-only candidate [patch](transport.patch) is based on cde8b75. It keeps the existing OpenCV child process, frame budget, sampling, resolution, recovery and color conversion. The parent offers a Linux memfd **after** approving at least 32 MiB of decoded sampled RGB. The worker makes one write and seals it before returning the layout. The parent validates size and maps a writable private array. Small clips, missing support, failed creation and unsuitable output keep the queue path. Partial writes and failed seals return the regular array. Invalid descriptors, layout or mapping failures can still reject a request. This does not change the budget or bring oversized clips into support. The benefit depends on sampled pixel count, even for short 4K clips. Other decoders, image-only inputs and unbudgeted calls bypass this path.

| ID | Decoder | Scheduler | Instrumentation |
|---|---|---|---|
| B0P | Initial [B](../frame-transfer/transfer.patch) | Upstream | Host spans and encoder events |
| H1P | Same initial B | Experimental video prefill budget | Same as B0P |
| H3P | Same initial B | First video chunk only, as in G3W | Same as B0P |
| H4P | Same initial B | First chunk and spacing new large video admissions | Same as B0P |
| A0W | Upstream | Upstream | HTTP and metrics |
| F0W | Revised B | Upstream | HTTP and metrics |
| G1W | Revised B | Experimental video prefill budget | HTTP and metrics |
| G2W | Revised B | Same video budget plus a decode opportunity after heavy vision work | HTTP and metrics |
| G3W | Revised B | Limit the first video prefill chunk, allow full continuation chunks | HTTP and metrics |
| G4W | Revised B | First chunk and spacing new large video admissions | HTTP and metrics |

Only **A0W vs F0W** isolates the revised transport at upstream defaults. The scheduling interventions are separate diagnostics that change core behavior. They are excluded from the transport patch. The [last diagnostic diff](scheduler-study.patch) is provided for inspection and has not been qualified for production. No CLI prefill cap was used. Do not attribute a scheduling improvement to memfd.

## Workloads and measurements

- P replays the exact [original plan](../poisson-video/plan.json) with 259 admitted requests per service. Nine 400 responses from the original budget checks and four warmups per launch are excluded. Mix, small and large groups drain separately at caps C1, C4, C8, C16. Different clips are used across caps. The host also ran bounded CPU-only decoder validation during parts of these diagnostic replays. Use P to investigate the timeline, not as an isolated benchmark of the revised transport.
- W uses [a different replay](holdout.json), generated before the first W result, with a new seed, order, question assignment and longer generation budgets. The 121 requests per service use 59 distinct clips from the existing collection, 12 English or Chinese prompts and 320, 384, 448 or 512 token ceilings. Four other small clips are used for warmup. The 25 distinct large inputs start with a fresh application cache at C16. The following mixed groups at C4, C8 and C16 have 24, 30 and 42 requests and one-third large clips. They reuse clips from the first group. The OS page cache was not reset. There are no tracing wrappers or concurrent validation jobs from this experiment in W. Other CPU services were present, including a CPU container around G3W startup.
- Interarrival times are exponential at 12, 5, 8 and 14 requests per second for W. The initial request in each group arrives at zero. A client semaphore limits concurrency. Waiting in this queue is excluded from HTTP timing and included in arrival-to-end. The arrival stream can overload the service. Group throughput uses wall time through drain. This is a simulated workload, not a production trace. The data represent one launch per arm on a shared host.
- Completion timing covers the entire SSE response. First text is the first nonempty content delta. Count each request once if any two consecutive nonempty text deltas are more than 500 ms apart. Individual deltas may aggregate tokens. Adjacent long gaps on different streams can reflect the same expensive step. We also count events and report P95 of the per-request maximum gap. Streaming quality has no hard bound from this test.
- Model input lengths are checked between matched runs. Greedy generation uses temperature zero, yet completion strings and lengths can differ. Output hashes are retained for auditing. Pixel identity does not establish semantic equivalence. See report.txt for counts, length stops and generated token ranges.

## How to inspect the traces

[Batch-level comparison](mixing.csv) lists execute_model spans that mix a single-token row with a row of at least 5,000 tokens. The encoder measurement is matched by its launch inside that host span. The gap column is the maximum observed text gap over 75 ms beginning between 5 ms before and 400 ms after that launch. The temporal match is descriptive. A single-token row need not always be a text decode.


Open the .json.gz files in Perfetto. Client and engine events use the same monotonic clock. The exported traces omit deferred encoder CUDA event query timestamps. The compressed raw .trace.gz files and corresponding .txt summaries retain actual encoder CUDA durations. Each execute_model label shows tokens per request for that step. The first timestamp on an encoder_gpu_elapsed row is the host launch time, the second is the later query, and the final field is the CUDA elapsed time. Host time, asynchronous waits and GPU intervals overlap. Do not add their durations. The .cg files contain before and after CUDA graph histograms.

- B0P had 31 gaps longer than 500 ms on 23 requests. Grouping simultaneous starts and ends within 5 ms produces 14 clusters. Twelve clusters overlap a long engine step with no process_outputs calls in the interior. Shortly before each such gap there was a batch with one or more decode rows and a prefill of about 8,190 tokens. Two other clusters span several encoder steps with small scheduled token counts. A short scheduled text chunk can still require expensive vision work.
- H1P applies a diagnostic 1,024-token aggregate prefill allowance to video requests while a running request is in decode. It reuses chunked prefill. With a single eligible prefill the whole original budget remains available. This differs from the existing per-request --long-prefill-token-threshold switch. The experiment is limited to the tested model and ordinary single-GPU scheduling. It is not a proposed general scheduler implementation.
- The remaining H1P gap was 547 ms in the mixed C16 replay for p857136.mp4. There were two process_outputs calls inside the gap. The trace shows consecutive encoder calls of 249, 239 and 348 ms near that interval, with only tens of tokens on the new prefill rows. The trace cannot attribute individual global output-processing calls to a given stream. It cannot distinguish delayed text assembly from other reasons why a particular stream has no content event. H1P removed the mixed steps with a single-token row and an over-5,000-token row. The measured encoder call count over 100 ms stayed at 94 in each replay.
- G2W builds on G1W and gives active decodes one step without further prefill after scheduling video encoder inputs with at least 1,024 embeddings. This exercises the existing defer_prefills mechanism as a way to separate back-to-back encoder calls.
- G3W instead relaxes the G1W limit for the first continuing prefill in a step. The motivation is to keep the chunk short when video encoding is expensive but let the scheduler use its normal budget after that. On these single-video prompts the later steps typically reuse encoder output. An in-progress prefill is only a proxy for that condition. The policy does not generalize to arbitrary multiple inputs, cache eviction or intervening recomputation without further validation.
- H4P and G4W add spacing to the H3P policy. When a step scheduled at least one video item with 1,024 or more encoder embeddings, the scheduler defers new heavy video prefills for the next two scheduler steps while decoding. It does not defer the continuation chunks of an already admitted request. This leaves opportunities for decodes to advance when successive encoder calls would otherwise occur on adjacent steps. The two-step interval and budget are experimental. The rule can cause head-of-line blocking in the waiting queue and does not promise that an HTTP text delta is emitted every step.


## Default path and rollout decision

[All matched results](tables.md) • [Mixed group breakdown](split.csv) • [Gap severity](events.csv) • [Candidate review](safety-check.md)

The fresh default A0W and F0W servers admitted 121 requests each. Across the three mixed loads, the revised transport increased requests/s by 16.3%, 17.1% and 7.7%. The number of affected requests in those groups fell from 27 of 96 to zero. These groups repeated previously seen large clips. Other orders have regressed. See the earlier [closed-loop C4 results](../frame-streaming) and the [first variable-length runs](../poisson-video). Answer lengths vary, with exact text hashes in 45 of 121 pairs. Do not interpret the point estimates as population averages.

On first use at C16, throughput increased from 0.705 to 0.744 requests/s (+5.5%). Mean first text fell from 9,245 to 7,004 ms. Mean completion from the HTTP POST fell from 19,672 to 19,268 ms. Including the client queue it was 25,050 to 24,983 ms. The improvement measured from simulated arrival is much smaller than that measured from HTTP dispatch. The number of gaps over 500 ms increased from 150 to 202, affecting 23 and 24 of 25 requests. The mean per-request maximum dropped from 863 to 686 ms, and the number of individual gaps over a second fell from 12 to 1. The single worst interval rose from 1,122 to 1,383 ms. The threshold and statistic matter.

The initial diagnostic pair shows a scheduling tradeoff. Across 259 matched requests B0P to H1P reduced 31 events affecting 23 requests to one event affecting one request. Summed group time was 178.92 and 177.81 seconds respectively. C8 mixed mean first text rose from 872 to 1,018 ms. No claim of uniformly improved latency follows from the lower gap count.

G1W observed zero gaps above 500 ms in the second workload. It preserved the gains on the mixed groups, but first-use large video throughput fell to 0.697 requests/s, 1.2% below upstream. G2W also saw zero such gaps but reached only 0.690 requests/s on the first-use group. Inserting the additional decode opportunity did not recover throughput on this load.

The [CUDA graph counters](graph.csv) cover each entire launch including warmup. All pure decode steps reported FULL capture on A0W and F0W. During prefill the number of NONE steps rose from 65 on F0W to 291 on G1W, with a similar total number of tokens in that category. G3W reduced the NONE step count to 90 for 302,014 tokens. Splitting prefill more often introduces additional work. These counters do not identify which kernels account for the difference.

G3W preserved most of the first-use improvement at 0.738 requests/s (+4.6% over upstream, about 0.9% below the transfer-only run). Mean first text was 7,243 ms, mean HTTP completion 19,312 ms, and mean arrival-to-end 24,930 ms. The longest text gap in 25 requests was 438 ms. On the 96 mixed requests, throughput rose by 20.4%, 18.5% and 5.8% over stock at C4, C8 and C16. The worst gaps were 280, 270 and 351 ms. These results use a scheduling overlay. The candidate transport by itself does not deliver these tail latencies.

On the original variable-length replay with profiling, the corresponding H3P intervention reduced 31 gaps in 23 requests to two gaps in two requests. Summed group wall time was 176.28 seconds against 178.92 for B0P. The largest interval was 662 ms in mixed C16, with the other at 549 ms in large C16. Both intervals crossed multiple engine steps, with two global output-processing calls during each interval. Neither coincided with the long prefill batches that explained the earlier C4 and C8 cases. All 13 large mixed batches in B0P had encoder events. H3P still had 15 such large mixed batches but none had a matching encoder event. This explains why separating the first video chunk from the large continuation chunks is worth investigating. It does not guarantee a bound on inter-token latency.

On H4P, spacing new large encoder admissions removed the two remaining pauses above 500 ms in this replay. The worst interval over 259 requests was 408 ms. Summed group time was 174.65 seconds. At mixed C16, mean first text increased from 721 to 811 ms compared with H3P (838 ms on B0P). Mean completion moved from 2,726 to 2,886 ms (2,849 ms on B0P). The same 94 encoder calls longer than 100 ms were observed in B0P, H1P, H3P and H4P. All 15 large mixed batches in H4P lacked a matching encoder event. The intervention changes when work runs, without removing the need for vision encoding.

The corresponding uninstrumented G4W first-use C16 group completed at 0.736 requests/s (+4.3% vs upstream) and 150.1 generated tokens/s. There were no intervals over 500 ms on the 25 requests. The longest was 435 ms. First text fell from 9,245 to 6,480 ms and HTTP completion from 19,672 to 19,140 ms. Mean time from simulated arrival through completion rose from 25,050 to 25,215 ms with backpressure. The higher throughput and lower time to first text did not reduce mean completion from arrival in that group.

G4W mixed throughput rose by 22.2%, 18.7% and 7.1% over A0W at C4, C8 and C16. No gap exceeded 500 ms across the 121 requests. There are still substantial pauses up to 435 ms. The C16 mixed P95 HTTP completion increased from 10,867 to 11,109 ms. Greedy response hashes matched stock on 45/121 pairs. F0W and G4W have the same number of matching hashes, which does not imply they produce the same answers. The threshold count alone does not establish perceived smoothness, quality or an SLA.

**Decision.** Keep the transport and scheduler investigations separate. The combined result is promising on these two replays. Only one launch per configuration was measured, and the two replay series use different revisions of the transport. Holding traffic fixed does not hold model completions or runtime batching fixed. The standalone patch still has a first-use streaming tradeoff on the default scheduler. Hold an unconditional upstream rollout. A scheduler proposal would need a fairness and progress argument, coverage of multiple videos and other concurrent inputs, and validation across other GPUs and cache policies. The experiment used a 1,024-token budget and a two-step spacing rule on one model. The timing results do not justify making those constants universal defaults.

## Validation and reproduction

- Source-only transport commit `be396d07e040542442d8094cc400b96633753998` on top of `cde8b75`. The exact working tree was used for the tests before the commit. [Patch](transport.patch), [pytest log](pytest.log), [pre-commit log](precommit-final.log). The diagnostic scheduler is a separate overlay.
- Original and revised decodes agreed on the 68 accepted clips for metadata, requested indices, returned indices, frame shape, SHA256 RGB bytes and charge. Exactly 25 clips used the mapping in the independent decode test. See [pixels.log](pixels.log). These are offline decoder checks, not a per-request cache or transport hit rate.
- [health.py](health.py) covers a lost worker after frame approval, a valid retry, 12 requests through four caller threads, a cancelled caller, charge rejection and a descriptor limit in a disposable CPU container. Cancellation releases the caller. The thread can still finish its decode. Check both /proc/self/maps and /proc/self/fd after work completes. On CPython 3.13.18 the revised live mapping retains zero file descriptors. Calls with 0 free descriptors at the approval callback used the ordinary result path. With 1 through 4 remaining descriptors they used shared storage. See [health.log](health.log). This does not test arbitrary descriptor races in the receiver or a globally exhausted service.
- The [earlier transport](../frame-transfer) failed with EMFILE at exactly one remaining parent descriptor under [the same pressure test](low.py). See [pressure.log](pressure.log). The parent now closes the already-transferred worker pipe endpoint before send_handle needs a temporary duplicate. The worker seals the data before reporting success, allowing fallback on sealing errors.
- A resource_tracker warning at Docker shutdown about one semaphore occurred across all ten launches, including stock A0W. The memfd path creates no named semaphores. This observation does not establish the cause of the warning.

Reproduce with [the original runtime and media instructions](../poisson-video). Place this folder as guard under q3vl-profile on the host. Apply [the original patch](../frame-transfer/transfer.patch) in a separate base worktree and copy its opencv.py as guard/orig.py. Apply transport.patch to the upstream base and copy the revised opencv.py and tests/multimodal/test_video.py to guard/final.py and guard/test_video.py. The CPU runner expects the original latest/tests tree and test dependencies. The materialized schedule overlays are experimental. Generate them in guard by running policy.py, policy2.py, policy3.py and policy4.py with an unmodified ../ipc-src checkout of cde8b75. Generate the instrumented modules under stall from the earlier [profiling script](../frame-streaming/instrument.py). Use guard/stall_hook.py for the new hooks. Copy the original plan.json from poisson-video into guard. The provided holdout.json is sufficient to replay W. To regenerate it, use holdout.py and make the original meta.txt available as ../field/meta.txt. The actual launch order was B0P, H1P, A0W, F0W, G1W, G2W, G3W, H3P, H4P, G4W. Use fresh output names for independent repeats. The service scripts stop their own container and require a free GPU. CPU-only tests use disposable containers without a GPU.

From the host directory containing q3vl-profile, run the following on a dedicated test machine.

```bash
bash q3vl-profile/guard/cpu final -m pytest -q tests/multimodal/test_video.py tests/multimodal/media/test_video.py -k 'opencv or edit_list or broken_frames or video_request_budget' --disable-warnings
bash q3vl-profile/guard/cpu orig /study/guard/low.py
bash q3vl-profile/guard/cpu final /study/guard/health.py
bash q3vl-profile/guard/check_pixels
bash q3vl-profile/guard/run B0P H1P
bash q3vl-profile/guard/run_holdout A0W F0W G1W G2W G3W
bash q3vl-profile/guard/run H3P H4P
bash q3vl-profile/guard/run_holdout G4W
```

From guard with the result files and the sibling poisson-video directory, regenerate summaries and Perfetto exports with the following commands.

```bash
gzip -dk *.trace.gz
python spans.py B0P > B0P.txt
python spans.py H1P > H1P.txt
python spans.py H3P > H3P.txt
python spans.py H4P > H4P.txt
python mixing.py B0P H1P H3P H4P > mixing.csv
python summarize.py B0P H1P H3P H4P A0W F0W G1W G2W G3W G4W > report.txt
python split.py B0P H1P H3P H4P A0W F0W G1W G2W G3W G4W > split.csv
python events.py B0P H1P H3P H4P A0W F0W G1W G2W G3W G4W > events.csv
python graph.py B0P H1P H3P H4P A0W F0W G1W G2W G3W G4W > graph.csv
python table.py > tables.md
python plot.py
python validate.py B0P H1P H3P H4P A0W F0W G1W G2W G3W G4W
```

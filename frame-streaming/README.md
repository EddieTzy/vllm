# Qwen3-VL C4 streaming gaps and long prefill scheduling

The [frame transport candidate](../frame-transfer) remains unchanged. These runs use the same pinned vLLM build, Qwen3-VL-8B-Instruct, RTX PRO 6000, CPython 3.13.18, greedy sampling and client-visible text deltas. A is stock OpenCV IPC, B uses the anonymous frame file. Each service starts independently, warms up with eight requests, then serves four shuffles of 46 variable-length real videos at closed-loop C4. Group boundaries drain requests. No performance numbers include startup or warmup.

## How to inspect the profile

Load AP.json.gz (stock) or BP.json.gz (candidate) at https://ui.perfetto.dev. These are custom host spans, including the client and server on a common monotonic clock. Each client row highlights gaps above 100 ms between successive nonempty text deltas. Each large request bar covers submission through first text. execute_model labels show scheduled token counts per request. Engine spans include asynchronous waits. They are not individual GPU kernel durations. CPU spans use separate tracks to avoid hiding nested events. The raw .trace files also include encoder_gpu_elapsed rows. Their final column is elapsed time in ms measured with CUDA events. The second timestamp is the deferred query time, so those rows are omitted from the Perfetto export.

On the original four shuffles (123, 125, 237, 319), the uninstrumented A6/B6 pair from the parent study had 0/11 requests with a gap over 500 ms respectively. The instrumented BP/AP runs reproduced 11/0, with six distinct clusters of stalls for BP. All 12 large initial prefill chunks ran alone on AP. On BP, 7/12 ran alongside one or more single-token requests. See mixing.txt. Every >500 ms stall coincided with an engine step spanning all but about 4 ms of the gap. Within the prior 400 ms there was a mixed batch containing 8189–8191 prompt tokens. There were no intervening frontend output processing calls in the interior of those gaps (5 ms excluded at each end). This supports head-of-line blocking on model work after faster media delivery changes batching. The data do not identify a single GPU kernel as the cause.

For example, in mix237, a batch of [1,1,1,8189] coincided with simultaneous ~705 ms gaps for three requests. One engine step covered ~702 ms of each pause and waited ~556 ms for results. The vision encoder measured ~347 ms on its CUDA stream. These intervals can overlap and must not be added. See coincidence.txt and analysis.txt.

## Intervention

The existing --long-prefill-token-threshold 1024 option caps each long prefill when more than one request is eligible. It does not truncate input, change frame sampling, or reduce the global 8192 token budget. A single eligible request can use the whole budget. The setting does not require the vision encoder to split an individual video. It is a deployment option, separate from the proposed transfer patch. No scheduler change is included.

- A6/B6 are prior uninstrumented runs. BP/AP use server instrumentation. B10/A10 use the cap without instrumentation on the same four shuffles.
- A11/B11 use the cap on four additional shuffles (401, 503, 607, 709). BH uses default scheduling with shared frames on these same shuffles. These are new orderings of the same videos, not unseen content. One launch per variant per shuffle set. The host is shared. Do not generalize to other concurrency, GPUs or prompt distributions.
- Compare A10/A11 to B10/B11 for the transport effect at the same cap. Compare B6/BH to B10/B11 for the scheduling effect using the same transport. A6 has no matching default-stock launch on the additional shuffles. The initial and additional sets use different ordering of service launches.

## Reproduction

Use the frame-transfer environment and file layout. Run instrument.py locally with the pinned upstream source available at ../ipc-src (no edits to the instrumented files). It generates file overlays and a launch script for the two profile runs. Place the generated files, stall_hook.py and the launch/run scripts under q3vl-profile/stall on the host. The server uses ipc/opencv.py for B arms and the unmodified module for A arms. Use bash q3vl-profile/stall/run BP AP, bash q3vl-profile/stall/run1024 B10 A10 and bash q3vl-profile/stall/run_hold A11 B11 BH. Copy the HTTP result logs from ipc/ and the raw traces from stall/. For offline analysis run:

```sh
python analyze.py AP BP
python coincidence.py AP BP
python mixing.py
python perfetto.py AP BP
python stats.py AP BP A6 B6 A10 B10 A11 B11 BH
python compare.py
```

Time to first text is client submit to first nonempty text delta. Completion includes the end of stream. Worst gap is the maximum interval between successive nonempty text deltas for each request. Percentiles use nearest rank across requests. These are not exact GPU token timestamps. Prompt token counts are checked in compare.py. Text hashes need not match under concurrent execution. See the parent study for decoded RGB and byte budget validation.

## Matched C4 results, 368 requests per arm

| Both services with long prefill cap 1024 | Stock IPC | Shared frames |
|---|---:|---:|
| Requests/s | 4.437 | 4.982 |
| Output tokens/s | 110.59 | 124.16 |
| First text, mean / P95 ms | 472 / 2174 | 377 / 1504 |
| Completion, mean / P95 ms | 848 / 3047 | 768 / 2491 |
| Worst gap per request, mean / P95 ms | 49 / 103 | 51 / 208 |
| Largest gap, ms | 386 | 405 |
| Requests with gap >250 ms | 7 | 6 |
| Requests with gap >500 ms | 0 | 0 |

With the same cap the shared path served 12.28% more requests/s. All prompt lengths matched, 306/368 output strings matched by hash. The longer P95 worst gap is a remaining trade-off, even though no gap exceeded 500 ms. The cap is not a guarantee of any latency bound. The earlier default-scheduling regression matters for an upstream patch that would otherwise enable the new path automatically.

Holding shared transport fixed, B6/BH versus B10/B11 moves throughput from 4.960 to 4.982 requests/s (+0.43%, effectively flat), mean first text from 386 to 377 ms and mean completion from 767.60 to 768.35 ms. Requests with a gap >500 ms fell from 24/368 (11 + 13) to 0/368 (0 + 0). P95 of the per-request maximum gap fell from 530 to 208 ms. See comparison.txt and metrics.txt. This is evidence for the deployment setting on this workload, not a fix to default vLLM scheduling.

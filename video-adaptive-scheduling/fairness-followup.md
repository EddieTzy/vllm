# Can multimodal prefill pacing preserve queue fairness?

**Decision. Keep the scheduler experimental.** Both revised policies reduced long gaps and fixed the ordering problem seen in the earlier C16 example. New single-video and multi-video arrivals still waited longer at the tail than with stock scheduling. The stock scheduling comparison includes the same frame-transfer patch B in every arm. These numbers do not measure shared memory against upstream IPC.

![Comparisons for the matched traffic](queue-comparison.svg)

## What changed

[Policy 11](pacing11.py) removes the cross-step completion gate, reserves space for decoding streams, and budgets new encoder work and language computation together. When the pacing budget prevents serving the next prompt, new admissions stop for that turn. If the stock encoder budget already cannot fit the item, the stock planner can still use cached inputs. [Policy 12](pacing12.py) also allows more work when a queue builds up and relatively little new encoding is needed.

See the [methods and replay instructions](fairness-methods.md) and [CPU comparisons](fairness-cpu.md). The main mixed replay at 2,048 scheduled tokens improved from a multi-video P95 of 790 ticks under the earlier policy to 449 under both variants, versus 416 with stock. At 8,192 the corresponding values were 159, 161, 143 and 98. These timings are in scheduling decisions. A short decode batch and a large prefill each count once. The two policies reproduced stock admissions and encoder dispatches on all [54 cached-prefix cases](warm-queues.md). The [alternate loads](alternate-loads.md) expose the remaining long tail under pressure. The tests do not establish a starvation bound.

## Real requests

Three independent launches on one RTX PRO 6000, in order X110, Z51, X120. All 675 measured requests completed. Earlier controls Z50 and X70 are included in supporting tables for comparison. They are excluded from this round's counts. Each arm used Qwen3-VL-8B-Instruct BF16 and replayed the same variable-length prompts, local media and randomized arrival plan. The primary mixed set covers 39 text prompts, 26 single-video prompts, 26 two-video prompts and 13 three-video prompts across C4, C8 and C16. The other groups include 25 first-use large videos at C16 and 96 mixed-size single videos. First text and HTTP duration begin at HTTP dispatch. Admission wait begins when the engine receives the request.

Policy 12 is the more promising follow-up for this workload. On all 225 prompts, output throughput was essentially flat at 232.6 vs 232.4 tokens/s and first-text P95 went from 5,636 to 5,558 ms. HTTP completion P95 increased from 23,113 to 25,294 ms. The mean first text for the 25 large clips was similar despite different components. The frontend was 349 ms faster on average, masking an additional 301 ms from arrival in the engine to first text.

The 500 ms cutoff alone overstates the improvement. Across all prompts, gaps over 250 ms increased from 1,291 to 1,916. Summing only time in excess of 250 ms and normalizing per 1,000 output tokens gives 6.17 vs 2.86 seconds. Pooled inter-event P99 dropped from 587 to 339 ms. The 79 response pairs with the same text hash had 79 vs 1 gaps over 500 ms. These comparisons do not establish performance for other arrival patterns, models or devices.

Across the 104 mixed prompts, neither candidate had a later engine arrival overtake an earlier request. Across the full workload, one request in X120 was overtaken by two later arrivals. The mixed single-video P95 wait improved over X70 but was still 249 ms above Z51. The multi-video wait was 79 ms higher than Z51. Strict ordering can still leave a long queue. These tradeoffs and the private extension interface argue against changing default vLLM scheduling.

## Competing text and video requests (104 per arm)

| Metric | Stock Z51 | Queue guard X110 | Guard with slack X120 |
|---|---:|---:|---:|
| Requests/s | 0.9263 | 0.9206 | 0.9319 |
| Output tokens/s | 232.4 | 230.4 | 230.2 |
| Mean first text (ms) | 1,195 | 1,153 | 1,205 |
| P95 first text (ms) | 3,473 | 3,207 | 3,476 |
| Mean HTTP duration (ms) | 9,420 | 9,588 | 9,480 |
| P95 HTTP duration (ms) | 21,819 | 21,596 | 21,024 |
| Admission wait P95 (ms) | 545.5 | 802.8 | 659.5 |
| Single-video admission P95 (ms) | 729.2 | 945.3 | 977.9 |
| Multi-video admission P95 (ms) | 585.2 | 693.6 | 664.0 |
| Requests passed by a later arrival | 1 | 0 | 0 |
| Missed steps between sampling dispatches | 1 | 0 | 0 |
| Requests with a gap >500 ms | 76 | 4 | 5 |
| Intervals >500 ms | 320 | 5 | 5 |
| Intervals >250 ms | 702 | 1,197 | 1,137 |
| Maximum gap (ms) | 1,417 | 771 | 971 |

## All workloads including large videos and single-video mixes (225 per arm)

| Metric | Stock Z51 | Queue guard X110 | Guard with slack X120 |
|---|---:|---:|---:|
| Requests/s | 1.1240 | 1.1137 | 1.1289 |
| Output tokens/s | 232.6 | 230.8 | 232.4 |
| Mean first text (ms) | 1,508 | 1,605 | 1,514 |
| P95 first text (ms) | 5,636 | 6,811 | 5,558 |
| Mean HTTP duration (ms) | 8,238 | 8,399 | 8,265 |
| P95 HTTP duration (ms) | 23,113 | 25,289 | 25,294 |
| Admission wait P95 (ms) | 222.8 | 579.9 | 455.3 |
| Requests passed by a later arrival | 2 | 1 | 1 |
| Missed steps between sampling dispatches | 1 | 0 | 0 |
| Requests with a gap >500 ms | 128 | 5 | 5 |
| Intervals >500 ms | 579 | 6 | 5 |
| Intervals >250 ms | 1,291 | 2,023 | 1,916 |
| Maximum gap (ms) | 1,417 | 771 | 971 |


## What the timelines show

In the [earlier timeline](prior-queue.log), later request 17 ran ahead of waiting request 11 and continued with its second, expensive video. In the [new timelines](new-queues.log) both candidates admitted 11 before 17. This resolves that example, but the older large request 3 can still hold up later admissions. Removing bypass alone cannot remove that wait.

At C4 both policies showed three simultaneous client gaps around 543 ms. In each run the corresponding host return followed a batch with 4,839 continuation positions and no new vision computation. At C16 the two gaps under policy 12 spanned multiple result returns. The larger gap was 971 ms, with three result returns for that request. The largest interval between host returns there was about 365 ms. The data do not identify a single GPU kernel or identify why these steps did not individually produce distinct nonempty HTTP text updates. Follow-up tracing would need to link sampled tokens, detokenization and streaming delivery.

### Data

- [Service measurements by concurrency](fairness-http.md), [aggregate comparisons](streaming-queue.md), [machine-readable metrics](streaming_queue.csv).
- [Queue waits and progress](admission.md), [time to first dispatch](queue-audit.md), [request-level data](queue_details.csv), [mean latency by stage](latency-components.md).
- [Gap sensitivity](pause-distribution.md), [steps near individual pauses](pause-steps.csv), [same-answer and length-matched subsets](response-pairs.csv). Output lengths and response hashes can differ. Same-answer subsets were selected after the run.
- Download the Perfetto trace for [stock](Z51.joined.json.gz), [policy 11](X110.joined.json.gz) or [policy 12](X120.joined.json.gz). The raw JSONL and compressed steps are adjacent to the traces.

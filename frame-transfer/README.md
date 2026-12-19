# OpenCV frame transfer in Qwen3-VL HTTP serving

Follow-up to the [CPU diagnostic](../main-validation/tail). This isolates the transfer change. The MP4 timeline shortcut is absent from both builds.

## Candidate

The parent approves the normal decoded frame charge and offers an anonymous Linux memfd over the existing budget pipe for charges of at least 32 MiB. The worker writes contiguous RGB uint8 frames if their size matches the approved budget and returns shape and metadata. The parent seals against further writes or resizing before checking the file size and mapping a writable private view. Each endpoint closes its own descriptor. This retains a worker-side copy. Frame reading and view lifetime in the consumer count toward the observed performance. An unbudgeted call, small result, unavailable memfd creation, differing output size or incomplete write uses the ordinary queue. Unexpected mapping errors fail the request. No shared filenames or named shared-memory segments.

## Environment and reproduction

- RTX PRO 6000 Blackwell 96 GB. Qwen3-VL-8B-Instruct BF16. CPython 3.13.18, torch 2.14.0+cu132, flashinfer-python 0.7.7 with JIT, transformers 5.22.0, OpenCV 5.1.0. Local container name in the scripts is a base image label. Both CLI and worker use the isolated environment under /study/ipc/.venv.
- Upstream checkout cde8b75cbcdb2f8b434468b9b739845c24c6863a. The official a6768a2ac wheel from [main validation](../main-validation) plus the only subsequent changed runtime module (Sparse MLA) is used for both arms. Compare version files and SHA256 against the checkout and candidate in transfer.patch. No rebuilt CUDA extension. A Python 3.12 preflight and an interrupted startup before fixing missing CPython fcntl constants are excluded.
- In the same host layout as the parent study, place the wheel under latest/main.whl, current sparse_mla_attention.py under latest/, model under model/, and inputs under media/. Mount q3vl-profile at /study. Use setup inside a compatible CUDA container. Apply transfer.patch separately, copy its opencv.py under ipc/, then run bash q3vl-profile/ipc/run13 B5 A3 A4 B4 from the host parent directory. Each arm has its own service start. B5/A3 are pair 3, A4/B4 pair 4. Test scripts additionally use the upstream tests, assets and test plugins under latest/, plus the patched test_video.py under ipc/.
- Same [input list](../media.sha256) subset as previous HTTP runs. Video files via file URLs, 2 fps, no prefix cache or MM processor cache, 4 loading threads and up to 4 active sequences. Streamed chat completions, greedy, max 64 output tokens. Same scene description question, original variable video lengths. Eight warmup requests excluded at each start. C1 covers 46 videos once. C4 replenishes slots continuously within each of four independently shuffled groups of 46 (seeds 123, 125, 237, 319). No external network or upload time. No Poisson arrivals.
- Each REQ records group, concurrency, file, time to first nonempty text in ms, completion ms, prompt and output tokens, response SHA256 and start monotonic ms. GROUP records elapsed seconds. Throughput uses total requests over total group time. P95 uses nearest rank. Run python report.py 3 4 and python details.py. monitor.py sampled API process mappings every 200 ms in each arm. Samples confirm path use but cannot count all hits.

## Primary results

920 completed HTTP requests across four launches, 460 per arm excluding warmups. Every pair used the same video and prompt. The candidate is the only arm with observed vllm-video mappings. Three out of 46 inputs qualify (55,296,000, 211,009,536 and 323,481,600 bytes). The remaining 43 still share the service with them. No inference about workloads containing only small videos. Another lightweight CPU service was visible during pair 4. Spot checks showed no other GPU processes during measurement.

| Metric | C1 stock → candidate | C4 stock → candidate |
|---|---:|---:|
| Requests/s | 1.655 → 1.776 (+7.33%) | 4.509 → 4.929 (+9.32%) |
| Output tokens/s | 41.01 → 44.01 | 111.95 → 122.72 |
| Mean time to first text (ms) | 331 → 290 | 518 → 396 |
| P95 time to first text (ms) | 1605 → 1418 | 2078 → 1601 |
| Mean completion (ms) | 604 → 563 | 834 → 770 |
| P95 completion (ms) | 2033 → 1845 | 2519 → 2477 |
| P95 time from first text to completion (ms) | 398 → 396 | 482 → 913 |

C4 throughput increased 9.62% and 9.03% by launch pair. All eight paired C4 groups improved throughput (3.46–13.75%). C4 P95 completion worsened 12.25% in the first pair and improved 9.87% in the second. Pooled results hide this variation. Sample sizes and repeated inputs limit tail estimates. The 55 MB clip's C4 average time to first text increased from 1563 to 1672 ms. The 211 and 323 MB inputs saw mean reductions of 696 and 1023 ms. For the other 43 clips, the average fell from 356 to 262 ms but only 176/344 individual comparisons improved.

C4 post-first-text time exceeded 700 ms for 1/368 stock and 24/368 candidate requests. In 23 of those 24, a different request with at least 8,000 prompt tokens delivered first text during that interval (overlap.py). This association does not establish a scheduling cause.

### Validation

- Updated main source and test patch in transfer.patch. Ruff check, format and diff whitespace checks. 36 tests passed in the targeted selection. No full CI run.
- 46/46 RGB SHA256 and frame byte charges matched previously saved [stock hashes](../main-validation/pixels.log). Three consecutive budget rejection / successful retry cycles showed no surviving parent frame mappings. Tests do not exhaustively cover process teardown or descriptor pressure.
- Prompt lengths matched for all 460 pairs. Greedy text hashes matched 92/92 C1 and 299/368 C4. Concurrent results are not identical. No semantic quality assessment. No claim that altered execution order fully explains these differences.

## Streaming follow-up and decision

A separate C4 pair used run_gaps A6 B6 and gaps.py (368 additional requests). gapreport.py measures intervals between nonempty text deltas at the HTTP client. These are not necessarily token intervals. Requests/s rose from 4.369 to 4.914. However, 11/184 candidate requests versus 0/184 stock saw a gap above 500 ms. The P95 of each request's worst gap increased from 119.50 to 529.64 ms. The longest gap went from 213.02 to 710.29 ms. Several concurrent requests stalled together. The pooled P95 of all gaps (27.17 to 28.05 ms) obscures this. This is one additional launch pair, separate from the primary results. Other CPU containers were visible on the shared host during testing.

Hold the upstream PR until server-side timestamps can separate frontend pauses, visual encoding, prefill and scheduling. Earlier delivery of large arrays could change when expensive work overlaps existing streams. This is a hypothesis. Do not infer general streaming improvement from the higher throughput. The Linux-only candidate also needs descriptor-pressure and cancellation coverage and review of portability and scope.

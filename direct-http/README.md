# Direct RGB destination vs frame transfer on Qwen3-VL

This follows the [direct output probe](../direct-rgb), [memfd experiment](../frame-transfer) and [streaming investigation](../frame-streaming). No MP4 demux shortcut or scheduler patch. Same environment as the previous runs, Qwen3-VL-8B-Instruct BF16 on one RTX PRO 6000 96 GB with CPython 3.13.18 and PyTorch 2.14.0+cu132. Main checkout cde8b75cbcdb2f8b434468b9b739845c24c6863a uses the official a6768a2ac wheel with Sparse MLA source overlay. See version files for runtime hashes.

- A uses the unmodified OpenCV worker.
- B is the previous transport candidate. After RGB assembly, the worker writes the complete array into an anonymous file and returns layout metadata.
- C uses the direct destination candidate in candidate.patch. After budget approval, the worker reserves the file and maps it writable. For ordinary matching reads, cvtColor targets the mapped RGB slice directly. If OpenCV returns a different buffer the worker copies that frame. Short outputs detach from the mapping before it closes. Recovery or allocation failure can use the older path. The parent verifies and seals the file before consuming the output. OpenCV still retrieves a BGR frame. This is not end-to-end zero-copy.

## Experiment

Use [the parent setup](../frame-transfer) and place the upstream module with candidate.patch applied at direct-http/opencv.py. Retain B in ipc/opencv.py. From the parent of q3vl-profile run bash q3vl-profile/direct-http/run A C B. Use report.py for HTTP summaries. Each arm starts a separate server. All use --long-prefill-token-threshold 1024 and --max-num-seqs 4. The 32 MiB threshold is unchanged for B and C. Only draw.mp4, pedestrians.avi and Big_Buck_Bunny_720_10s_10MB.mp4 qualify. No change to model, sampled frames, output limits or prompts.

Each arm has eight warmups excluded from measurements. C1 has one pass, C4 eight closed-loop shuffles of 46 real clips each. Seeds 123, 125, 237, 319, 401, 503, 607, 709. Total 1,242 formal requests. First text is the first nonempty delta. Worst gap is the maximum time between consecutive nonempty text deltas per request. All timings are client-visible. Nearest-rank percentiles. These are repeated clips in a single launch per arm. Differences smaller than launch or order variation should not be treated as conclusive. Stock and both variants use a shared host and local video URLs.

## End-to-end results

| Metric | A stock | B shared | C direct |
|---|---:|---:|---:|
| C1 requests/s | 1.683 | 1.804 | 1.857 |
| C1 first text mean / P95 ms | 320 / 1495 | 281 / 1393 | 266 / 1361 |
| C1 completion mean / P95 ms | 594 / 1924 | 554 / 1819 | 538 / 1789 |
| C4 requests/s | 4.532 | 5.006 | 4.957 |
| C4 output tokens/s | 113.04 | 124.37 | 123.02 |
| C4 first text mean / P95 ms | 450 / 1726 | 365 / 1573 | 367 / 1503 |
| C4 completion mean / P95 ms | 834 / 2848 | 764 / 2468 | 771 / 2469 |
| C4 P95 of per-request worst gap, ms | 104 | 211 | 214 |
| C4 requests with gaps over 250 / 500 ms | 5 / 0 | 11 / 0 | 9 / 0 |

C improved C1 requests/s by 2.97% over B, but only three of the 46 requests take the new path. Their first text improved by 31, 90 and 166 ms, accounting for about 40% of the summed first-text difference. The other clips also ran faster even though their transport was unchanged. The full C1 difference cannot be attributed to direct writes. C4 C vs B was -0.99% (2/8 shuffles faster). No evidence of incremental C4 speedup. Other CPU containers were visible during the study. No simultaneous GPU workload was observed at spot checks.

Across all arms prompt token counts matched and all C1 text hashes matched. At C4 B/C text hashes matched for 309/368 requests. No claim of deterministic concurrent generation or semantic equivalence. See report.txt for all pairwise counts. Retain B as the simpler candidate. Neither transport alone addresses the previously observed streaming trade-off under default prefill scheduling.

## Independent CPU checks after HTTP shutdown

- Run tests.sh and verify.sh in the same host layout. The regression selection passed 36 tests. Forcing shared transport for all 46 clips matched reference RGB hashes and decoded byte charges. A child abort after a partial write left the test parent alive with no retained frame descriptors or mappings. Subsequent large decode and three budget rejection/retry cycles passed. The fault test covers the process pool, not the full HTTP service.
- Run profile.sh and profile_report.py. Each arm gets one separate persistent worker. B and C each warm up on the three qualifying clips. Then C/B/B/C was measured with identical data, checking decoded hashes and verifying C used the mapped destination. The timed interval spans submission through receiving and mapping the output, excluding file read and hash. Two timed observations per clip per arm are exploratory. C versus B mean times ranged from -1.25% to +1.22%. Peak worker RSS was 2321 vs 2313 MiB. This is worker RSS, not total host or GPU memory. Mapped pages can count toward RSS. No evidence of a meaningful reduction.
- An initial offline script named profile.py shadowed the Python standard library module. The successful run uses worker_probe.py. No performance figures include failed runs.

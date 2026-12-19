# Qwen3-VL MP4 probe on full vLLM main

Upstream commit a6768a2ac6de2f22e2f4e48140feda967ecb6cac. Official x86_64 wheel vllm-0.36.0rc1.dev420+ga6768a2ac downloaded from the commit-specific wheels.vllm.ai index. SHA256 baaea306acb25380f0cd8dd61e59da4e7fdb3ad2da8b246aa130771fcf361e48. PYTHONPATH selected the unpacked wheel for the CLI and workers. Matched torch 2.14.0+cu132, flashinfer-python 0.7.7, transformers 5.22.0, PyAV 16.1.0. The older optional FlashInfer cubin packages were ignored by FlashInfer, which used JIT. Same RTX PRO 6000 96 GB, Qwen3-VL-8B-Instruct BF16 and media as the previous [timeline study](../timeline/README.md).

This run uses separate processes. A launched the unmodified wheel, B launched the same wheel with only the candidate OpenCV source mounted. No file-based request switching. Compare versionA and versionB for the runtime module paths and source checksums. Check the server commands in launch. The image is local. To reproduce, use a matching CUDA environment, unpack the pinned wheel under latest/pkg, provide dependencies under latest/deps, and mount model and media under /study. API requests use local file URLs. The offline test image stop_sign.jpg comes from the vllm-public-assets bucket under vision_model_images.

## Candidate

Check the packet timeline in the existing OpenCV worker before seeking. Use optional PyAV only on eligible single-video-stream H.264 or HEVC MP4 with an ftyp header, 2–2048 advertised frames and up to 16 MiB input. The caps are conservative experimental choices to bound the extra probe. Reject missing or negative timestamps, discard/corrupt flags, count disagreement and invalid NAL framing via the corresponding bitstream filter. The fallback remains OpenCV's end seek. No frame retry, no decoder or pixel transform replacement, no model or scheduler change. The bitstream filter screens for malformed packet framing, but cannot guarantee fully decodable frames.

## Measurement

client.py sends streaming chat completion requests to the local HTTP server. Two C4 warmup groups of four per server are excluded. Natural videos are shuffled deterministically, with the same orders across A and B. For each arm, 46 mixed and 24 MP4-only requests at C1 and two orders of each set at C4. The MP4 workload replays the same subset. 420 measured calls from 46 distinct files. Closed loop, prefix and processor caches disabled, greedy output capped at 64 tokens. First text is the first nonempty content delta. Full latency includes stream completion. report.py pools count over wall time for throughput. audit.py checks matching video IDs and token counts. These are descriptive measurements on a single machine, one launch per arm. Separate test containers also ran during portions of the experiment. No statement of statistical significance.

## Checks and scope

- candidate.diff contains the two-file patch. Use git apply --unidiff-zero candidate.diff in a clean checkout at the pinned SHA. Mount the resulting opencv.py as latest/candidate.py. The normal-context patch is available separately in the workspace.
- Tests use the same checkout's tests/multimodal/test_video.py and tests/multimodal/media/test_video.py. Filter: opencv or edit_list or broken_frames or video_request_budget. The first combined run had 27 passes and 9 missing S3 image failures in a network-disabled container. After placing the official stop_sign.jpg in the offline asset cache, all nine passed (see tests.txt). 36 unique tests passed, not the full vLLM test suite. Both added tests passed, including the missing-PyAV path.
- check.py uses the original and candidate modules side by side with real isolated decoder workers. 46 workload clips, one extra stream-copy trim and 11 additional remux, VFR and trim controls. All 58 matched in decoded RGB SHA256, source metadata, planned indices, returned indices and byte charges. Both arms denied an over-budget request. 28 took the probe shortcut. Individual worker timings in pixels.log include cold starts and are not used for performance claims. The upstream broken-file regression tests validate skipped frames. The damaged clip is not one of the 58 RGB comparisons.
- Ruff lint, formatting and git diff --check passed for both modified files. No upstream PR opened.
- HEVC and H.264 only. PyAV is optional, so deployments without that package do not get the acceleration. The bounds exclude long or large media. Sampling indices and pixel equality on this sample do not prove coverage of every edit list, malformed bitstream or VFR stream. End-of-stream seeking can also be needed for unusual files whose packet flags do not expose a discrepancy.

## Independent repeat

The first pair started A then B. A portion of each deployment overlapped offline tests, including CPU activity. A second pair in independent/ started B then A after all tests were done, each on an otherwise idle GPU, without other containers. Same wheel, SHA256s, sampling, workload and scripts. Both pairs contain 420 measured calls each, 840 in total (plus 32 warmups). Treat the independent repeat as primary. For each pair run report.py and audit.py with the pair's directory as working directory. aggregate.py reports both pairs descriptively and includes each separate group. Only the weights and compiled artifacts are reused across launches. Input video files were local. This is a small paired workload with shared input samples across runs, not a production traffic distribution.

## Results and decision

Primary sample, independent B then A. Latencies in ms, A → B.

| Inputs | Requests/s | Mean first text | P95 first text | Mean completion |
|---|---|---|---|---|
| Mixed C1 | 1.726 → 1.746 (+1.15%) | 306.5 → 298.8 | 1510 → 1440 | 579.2 → 572.6 |
| Mixed C4 | 4.514 → 4.380 (-2.97%) | 482.5 → 502.6 | 2021 → 2486 | 798.2 → 822.3 |
| MP4 C1 | 1.521 → 1.585 (+4.22%) | 369.4 → 342.8 | 1466 → 1407 | 657.5 → 630.9 |
| MP4 C4 | 3.500 → 3.617 (+3.34%) | 525.8 → 499.7 | 2263 → 2278 | 876.2 → 866.2 |

210/210 prompt lengths matched. 70/70 C1 and 124/140 C4 generated responses matched by hash. No claim of text equivalence at concurrent load. The largest mixed C4 first-text increases in shuffle 125 were ssv215.webm (159.50 → 2337.12) and sample_demo_1.mp4 (342.48 → 2486.44). The first does not take the MP4 shortcut. More detailed queue and decoder timing is needed to attribute the tail behavior.

Pooling both pairs descriptively, MP4-only throughput improved 4.67% at C1 and 5.12% at C4, while mixed throughput changed +2.69% and -0.39%. The independent mixed C4 result includes a 23.05% P95 first-text increase. Hold the upstream change pending further study of that tail and the trade-off of an extra container parser.

## Main update after the benchmark

The patch applies unchanged to cde8b75cbcdb2f8b434468b9b739845c24c6863a. The three intervening commits left the multimodal code, its tests and Qwen3-VL model unchanged. For the focused regression run we mounted the only changed runtime module (Sparse MLA) from that revision over the a6768a2ac wheel alongside the candidate. The MP4, edit list and broken frame selection in latest.sh passed (4 passed, 129 deselected). Ruff checks, formatting and git diff --check passed on the updated checkout. HTTP measurements above remain pinned to a6768a2ac.

[Follow-up CPU investigation of slow requests and decoded frame transfer](tail/README.md)

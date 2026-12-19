<!-- markdownlint-disable -->

### Motivation

Isolating OpenCV video decoding in a child process protects the API server from native decoder faults ([#60612](https://github.com/vllm-project/vllm/pull/60612)). Sampled RGB frames can be hundreds of MiB even for short, high-resolution videos. Sending them back through the process pool result queue adds serialization and copying before vision preprocessing can start.

### Modifications

- Reuse the existing decoded-byte budget handshake to offer a Linux memfd for outputs of at least 32 MiB. Keep the decoder in the worker.
- Write eligible contiguous RGB arrays once. Seal the file and validate the layout and length before returning a private writable NumPy view.
- Leave the regular queue in place for unbudgeted calls, small buffers, unsupported platforms, unsuitable arrays, and failed creation, write or sealing. Test ownership, invalid layouts and worker recovery.

There is no resize, frame selection, model, scheduling or CLI change. [#60985](https://github.com/vllm-project/vllm/issues/60985) proposes early resizing. [#71676](https://github.com/vllm-project/vllm/pull/71676) covers hardware decoding. A search of open issues and PRs found no matching OpenCV result-queue replacement. AI assistance was used for the code, tests, experiments and this description.

### Result

Qwen3-VL-8B-Instruct BF16 on a single RTX PRO 6000 Blackwell 96 GiB, Python 3.13.18, default scheduling and caches. Base `cde8b75cbcdb2f8b434468b9b739845c24c6863a` → candidate `be396d07e040542442d8094cc400b96633753998`. One independent launch per variant. Requests stream over loopback with local videos, varied English and Chinese questions, Poisson arrivals and client concurrency caps. The first group uses 25 fresh large clips. Mixed groups reuse clips and are one-third large by count.

| Workload | N per arm | Requests/s | Change | First text ms | Completion ms | P95 worst gap ms | Requests with gap >500 ms | Gaps >500 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| large C16 | 25 | 0.705 → 0.744 | +5.5% | 9245 → 7004 | 19672 → 19268 | 1122 → 726 | 23 → 24 | 150 → 202 |
| mix C4 | 24 | 1.014 → 1.179 | +16.3% | 1112 → 578 | 3423 → 3118 | 615 → 264 | 2 → 0 | 2 → 0 |
| mix C8 | 30 | 1.665 → 1.949 | +17.1% | 1220 → 531 | 3685 → 3259 | 661 → 270 | 9 → 0 | 11 → 0 |
| mix C16 | 42 | 2.434 → 2.621 | +7.7% | 1246 → 543 | 4984 → 4524 | 622 → 375 | 16 → 0 | 23 → 0 |

HTTP latency starts at dispatch after client queueing. A gap is the time between successive nonempty text deltas. Faster video delivery can overlap long vision and prefill work with active output streams. The fresh large C16 run had more pauses over 500 ms on the candidate. Its longest gap rose from 1.12 to 1.38 seconds. This trade-off is unresolved on stock scheduling.

[Raw timings, full startup commands, tests, scripts, separate scheduler diagnostics and Perfetto traces](https://github.com/EddieTzy/vllm/tree/records/qwen3vl-visual-baseline-20261219/video-streaming-checks). Only A0W and F0W measure this exact patch against upstream. No results from the scheduler experiment are credited here.

---

### Details

The runtime uses the a6768a2ac wheel with the only intervening vLLM runtime file update through cde8b75 overlaid. The supplied logs include checksums. A separate CPU replay matched RGB bytes, metadata, sampled indices and byte charges on 68/68 admitted clips, with 25 using shared storage. Generated answers can differ under concurrent greedy decoding. No semantic quality claim. There is still one worker copy, and each buffer counts toward host memory. The threshold is based on decoded sampled data. Small videos continue through the existing path.

The test run used the exact source and tests in `be396d07e040542442d8094cc400b96633753998` with the repository's test fixtures.

```bash
python -m pytest -q tests/multimodal/test_video.py tests/multimodal/media/test_video.py -k 'opencv or edit_list or broken_frames or video_request_budget' --disable-warnings
```

```text
37 passed, 151 deselected, 4 warnings in 95.63s (0:01:35)
```

Pre-commit passed. No full CI or non-Linux run.

---

<details>
<summary> Pull Request Checklist </summary>

- [x] I used vLLM's `/pr-checklist` skill. (Mandatory for agents, optional for humans).
- [x] AI assistance was used during the creation of this PR.

- [ ] **Design Fit:** Minimizes impact on core components, reuses existing functionality, and justifies added complexity.
- [ ] **Testing and Validation:** Validates the change and ensures any added tests are meaningful and reliable, with CI coverage or documented CI resource constraints and validation performed outside CI.
- [ ] **Code Quality and Style:** Keeps code and comments clear and concise, and updates relevant documentation and examples.
- [ ] **Pull Request Contents:** Includes a brief summary and relevant links, supports claims with evidence, explains root causes and implementation trade-offs, and follows the contributing guide.
</details>

**BEFORE SUBMITTING, PLEASE READ <https://docs.vllm.ai/en/latest/contributing>** (anything written below this line will be removed by GitHub Actions)

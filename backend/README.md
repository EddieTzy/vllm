# ViT backend replay and video ingest probes

Same single-card setup and media as the parent baseline. Scripts are diagnostics for vLLM 0.35.0 in an isolated process. The experimental switches are global and unsafe for concurrent requests. Run from /study with the same mounts. No model changes.

## Attention

Run capture.py then bench.py. Each case uses real layer 14 Q/K/V and reference output in original strided layout. Vision head size is **72**, with 16 heads. The 96 in the FA2 kernel name is a kernel specialization. Cases 0–5 use the parent order. Timings in bench.txt are CUDA event medians in milliseconds per layer over six alternating rounds of three calls, after one correctness call. L2 is relative to FA2. The three uppercase backend names use dense equal-length groups, valid for these individual samples only. fi = FlashInfer cuDNN with precomputed offsets. The container had mismatched optional FlashInfer cubin packages and fell back to JIT. No universal improvement over FA2. These are operator results only.

## Video

Run media_test.py and lazy.py separately. For the extra regression clip, run
```
ffmpeg -ss 2.7 -i media/sample_demo_1.mp4 -t 0.5 -map 0:v -c copy media/trimmed.mp4
```
A uses the stock OpenCV loader. B in media_test.py reuses a retrieval buffer and writes RGB directly to destination. B in lazy.py instead defers the end seek for positive header counts and fps. If the last advertised frame is missing, discard and repeat with stock metadata. Compare the entire metadata dict and SHA256 of all RGB bytes every time. First AB is warmup followed by ABBA ABBA, medians in ms. Run med.py against the included data files.

| Input | Reuse A / B | Deferred seek A / B |
|---|---:|---:|
| Reading | 151.66 / 165.49 | 177.94 / 93.40 |
| Drawing | 1299.96 / 1304.90 | 1286.17 / 994.55 |
| Pedestrians | 541.13 / 518.25 | 517.19 / 530.73 |
| Trimmed MP4 | — | 98.66 / 125.74 |

All pixels and metadata matched in this check. The trimmed file advertises 82 frames and presents 14. The retry is expensive. See upstream #48608 and #66466. Any production change must preserve edit-list handling and decoded-byte accounting, bound allocations for incorrect headers and avoid duplicate charging on retry. Latest main also has process isolation (#60612), which needs separate testing. No recommendation to deploy the probe.

## End-to-end C1

Run abvideo.py >abvideo.log then e2e.py. One warmup per video followed by ABBA in a single process, three videos per round, two observations per input per arm. B uses deferred seek only. Metrics in video.csv are from chat entry through first token and completion. Answer hashes match across four calls per input. The control trim was tested only in the loader.

| Video | Load A / B ms | First A / B ms | Full A / B ms |
|---|---:|---:|---:|
| Reading | 183.0 / 90.3 | 349.8 / 253.4 | 546.9 / 450.4 |
| Drawing | 1224.4 / 908.3 | 2642.6 / 2335.2 | 2923.7 / 2615.4 |
| Pedestrians | 514.6 / 488.8 | 1582.4 / 1564.9 | 2187.3 / 2169.9 |

Promising on these two MP4s only. This sample cannot establish a general speedup or concurrent throughput.

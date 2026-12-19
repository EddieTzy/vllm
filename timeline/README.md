# Qwen3-VL video loader follow-up

Exploratory measurements, no production switch. vLLM 0.35.0 under the same RTX PRO 6000 setup as the parent study. Overlaid the OpenCV decoder from upstream a6768a2ac6de2f22e2f4e48140feda967ecb6cac, including the isolated worker and parent-side budget handshake. Added the corresponding SampledFramesCharge.current accessor to the installed base module. Not a full build of main.

## Hypothesis

OpenCV's seek to the end and back to verify the header count can cost a large fraction of video loading. The earlier optimistic retry was costly on trims. Probe B uses optional PyAV to scan packets before sampling for MP4 with ftyp, one H.264 or HEVC stream, more than one and at most 2048 reported frames. Skip the end seek only if counts agree and packets have usable timestamps without discard or corruption flags. These checks are heuristic. The limit is experimental, not tuned. Preserve the exact stock path on other containers. A is stock. The file flag in make.py is for drained-group diagnostics only.

## Inputs and protocol

- 20 MP4 clips from Moments_in_Time_Raw.zip and 20 WebM clips from ssv2_video.zip, sampled separately with random.Random(20261219).sample over sorted entries from OpenGVLab/MVBench on Hugging Face. See ids.txt for mappings.
- Additional media from raushan-testing-hf/videos-test (sample_demo_1.mp4, sample_demo_3.mp4, sample_video_2.avi, Big_Buck_Bunny_720_10s_10MB.mp4), draw.mp4 and pedestrians.avi as in the parent record. Cooking_cake.mp4 and karate.mp4 were downloaded but excluded before testing because of the decoded frame volume. No results claimed for them.
- 46 distinct inputs for HTTP, 24 MP4, 20 WebM and two AVI. Includes an animated clip. Ancillary controls use a stream-copy trim (parent backend study), 11 additional remux or timing variants (edges.sh), and upstream test fixtures.
- CPU test compares indices, source metadata, pixel hashes and decoded byte charges. Two calls per arm per video in check.log. First-use worker overhead remains in raw logs. Edge checks have one call per arm and are not performance evidence.
- Streaming OpenAI-compatible HTTP over loopback, local video URLs at 2 fps, Qwen3-VL-8B-Instruct, greedy decoding, 64-token ceiling. Time to first nonempty text delta from request start. Completion includes receiving the stream. Closed loop refill. No HTTP media transfer. Prefix and processor caches disabled.
- Same inputs in each paired group of 23. C1 one ABBA, C4 four shuffles alternating ABBA and BAAB. Groups drain between arms. Warmups excluded. Pool throughput by count / summed wall time, not by averaging percentages. Replays reuse the same 46 inputs. Dynamic batching can change output lengths.

## Reproduction notes

The exact local image tag in mount and serve is private to this test machine. Equivalent versions include vLLM 0.35.0, PyTorch 2.14.0+cu132, Transformers 5.22.0, PyAV 16.1.0, OpenCV 5.1.0.95. prepare.sh fetches the pinned sources and builds the two decoder variants. mount and serve are remote command templates that expect the study files as a tar stream over stdin. They reference q3vl-profile/model and q3vl-profile/media. The isolated tests used two worker slots per pool. Start the HTTP server with serve, then run client.py inside the container. In /code use again.py with seed 124, 125, 126 and mp4.py with 210, 211. Each run includes two warmup groups. Do not run two clients together. Only use the switch in disposable, isolated tests. Use pooled.py and pooled.py --mp4 to recompute pooled metrics without the GPU.

The loader probe did not compare a full vLLM checkout. It used the upstream decoder module and existing 0.35.0 Qwen3VLVideoBackend, whose class definition matches the pinned main. The optional PyAV import and a second demux pass may add latency on long clips. Inputs with low frame counts may still have a large compressed size. This experiment does not validate worst-case costs, all edit lists or all PyAV versions.

## Loader findings

47 inputs (46 original clips plus one trim) matched across A and B for RGB bytes, frame indices, source metadata and requested budget. Over-budget samples were rejected. All 11 extra timing and remux variants matched, including the six stream-copy cuts which fell back to stock. Among the 24 eligible MP4s the median per-video reduction in load time was 25.77% and 22 were faster. A worker startup outlier on Moments04 is retained. The loader ran during service startup, so use the separate service runs for latency conclusions.

The strict comparison on the upstream corrupted.mp4 fixture failed. The original alone produced four distinct pixel hashes in a direct OpenCV replay (see diagnose.txt). The differing frame positions vary across runs (see variable.txt). PyAV packet flags did not flag this file. A follow-up check of NAL framing via a separate bitstream filter detected this one example, but that filter was not used in any reported service run. Do not infer that packet checks detect arbitrary corruption.

## HTTP results

652 measured calls, 46 unique inputs. Mixed traffic used 46 clips per arm, one order at C1 and four at C4. MP4-only replay used the eligible 24 clips per arm, two orders each at C1 and C4. The second workload is a subset replay to isolate format mix. B made 234 fast-path calls including warmups, consistent with the eligible requests. No timing claims about transfer over external networks.

| Sample | Req/s A → B | Mean first text ms | P95 first text ms | Mean complete ms | Matching response hashes |
|---|---|---|---|---|---|
| Mixed C1 | 1.672 → 1.772 (+5.96%) | 326.9 → 293.5 | 1521 → 1428 | 597.9 → 564.3 | 46/46 |
| Mixed C4 | 4.215 → 4.267 (+1.23%) | 503.1 → 500.3 | 2638 → 2469 | 850.4 → 832.6 | 157/184 |
| MP4 C1 | 1.501 → 1.594 (+6.21%) | 382.1 → 343.1 | 1548 → 1461 | 666.3 → 627.3 | 48/48 |
| MP4 C4 | 3.112 → 3.271 (+5.09%) | 434.8 → 440.9 | 3011 → 2830 | 790.5 → 809.2 | 43/48 |

The mixed C4 changes by order were +3.44%, +1.41%, -0.43%, +0.73%. MP4 C4 changes were +7.08% and +2.62%. Pooled C4 output token counts were 4648 vs 4662 mixed and 1222 vs 1223 MP4-only. C4 text differs despite greedy sampling. Prompt counts matched. No attribution of the text changes to a specific cause. The observed benefits apply primarily to single-request latency. Mean MP4-only C4 latency regressed. Exclude claims of universal improvement or equality of decoded output on damaged videos.

## Additional diagnostic, separate from the service results

The strict comparison in regression.py and a subsequent assumption that only source indices 23 and 24 vary both failed. The edit-list control returned exactly 30 visible frames and matched the green-channel markers. The damaged input had identical metadata and valid indices but unstable RGB, so a damaged file cannot be certified pixel-identical by this experiment. The upstream broken-frame test requires matching counts and skipped broken frames.

To reproduce the additional guard, copy opencv_b.py to v1.py, run add_filter.py, then run filtertest.py with the input media mounted. This packet-level experiment exercises the mp4toannexb filter to identify damaged NAL framing. Only the corrupt fixture changed its routing decision. Replace opencv_b.py with v2.py for the separate replay.py worker diagnostic. The second guard adds work and still cannot guarantee detection of arbitrary corruption. It has no end-to-end measurement here.

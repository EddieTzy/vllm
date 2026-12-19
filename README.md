# Qwen3-VL-8B-Instruct visual baseline

RTX PRO 6000 Blackwell 96 GB, vLLM 0.35.0, torch 2.14.0+cu132. Qwen/Qwen3-VL-8B-Instruct revision 0c351dd01ed87e9c1b53cbc748cba10e6187ff3b. Local files via LLM.chat, single process C1, prefix and processor caches disabled, 2 fps target for videos. Three shuffled rounds, greedy generation up to 64 tokens. For traces only, limit generation to two tokens to focus on prefill. Trace order t0 to t5 matches the list below. No HTTP transit or remote fetching included.

- https://huggingface.co/datasets/huggingface/documentation-images/resolve/main/coco_sample.png
- https://github.com/sgl-project/sglang-omni/blob/main/tests/data/cars.jpg
- https://huggingface.co/datasets/huggingface/documentation-images/resolve/main/bee.jpg
- https://huggingface.co/datasets/raushan-testing-hf/videos-test/resolve/main/sample_demo_1.mp4
- https://github.com/sgl-project/sglang-omni/blob/main/tests/data/draw.mp4
- https://raw.githubusercontent.com/opencv/opencv/master/samples/data/vtest.avi (save as pedestrians.avi)

Place model and media under /study/model and /study/media. Use VLLM_ENABLE_V1_MULTIPROCESSING=0 and OMP_NUM_THREADS=6. Run python -u run.py >run.log 2>&1 then python summary.py. Run python stat.py /study/t*.json.gz for the device breakdown. Durations in milliseconds. The HF processor timing is nested inside preprocess. FIRST is measured at the first generated token in engine metrics from before chat. Trace GPU sums are based on launch correlation and may include overlap. They are separate from the unprofiled timing rounds.

## Observations

| Input | Prompt tokens | Median first | Full | Load | Processor | Vision GPU | ViT FlashAttention | Q/K copy + RoPE | Other model step GPU |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Cats |323|52|303|8|5|6.7|1.1|0.29|27.6|
| Cars |6065|745|1361|26|91|352.7|268.9|8.92|278.5|
| Bee |16247|3428|3834|133|334|2089.7|1853.6|27.29|868.0|
| Reading |2303|324|520|160|27|33.5|4.1|1.69|106.9|
| Drawing |12847|2768|3049|1344|429|346.6|163.3|20.52|652.0|
| Pedestrians |11933|1651|2253|555|329|174.9|14.7|17.75|589.0|

The last four columns are device duration sums from one separate short trace per input. FlashAttention and Q/K are subsets of vision. Other model step GPU includes language model prefill and a decode step. The host spans in breakdown.txt measure submission, not GPU completion. Do not add these columns to wall times. No performance change tested. Prioritize video ingestion and high-resolution vision attention over removing contiguous operations. Six distinct inputs are diagnostic examples only.

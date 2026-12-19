set -e
cd q3vl-profile
sudo docker run --rm --network none --cpus 8 -e VLLM_PLUGINS= -e OMP_NUM_THREADS=2 -e VLLM_MEDIA_LOADING_THREAD_COUNT=4 -e PYTHONPATH=/study/latest/pkg:/study/latest/deps -e HF_HUB_OFFLINE=1 -v "$PWD:/study" -v "$PWD/latest/candidate.py:/study/latest/pkg/vllm/multimodal/video_decoders/opencv_b.py:ro" --entrypoint python local/omni-profile:cu132-vllm035 -u /study/latest/replay.py >latest/replay.log 2>&1

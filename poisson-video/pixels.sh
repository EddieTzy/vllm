set -eu
cd q3vl-profile
p=/study/ipc/.venv/lib/python3.13/site-packages
sudo docker run --rm --network none --cpus=10 -v "$PWD/ipc/opencv.py:$p/vllm/multimodal/video_decoders/transport_b.py:ro" -e VLLM_PLUGINS= -e OMP_NUM_THREADS=2 -e VLLM_MEDIA_LOADING_THREAD_COUNT=1 -e HF_HUB_OFFLINE=1 -v "$PWD:/study" -w /study/field --entrypoint /study/ipc/.venv/bin/python local/omni-profile:cu132-vllm035 -u pixels.py >field/pixels.log 2>field/pixels.err

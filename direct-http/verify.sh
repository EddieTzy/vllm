set -eu
cd q3vl-profile
p=/study/ipc/.venv/lib/python3.13/site-packages
sudo docker run --rm --network none --cpus=6 -e PYTHONPATH=/study/latest/testdeps -e VLLM_PLUGINS= -e OMP_NUM_THREADS=2 -e VLLM_MEDIA_LOADING_THREAD_COUNT=2 -e VLLM_ASSETS_CACHE=/study/latest/assets -e HF_HUB_OFFLINE=1 -v "$PWD:/study" -w /study/latest -v "$PWD/ipc/test_video.py:/study/latest/tests/multimodal/test_video.py:ro" -v "$PWD/direct-http/opencv.py:$p/vllm/multimodal/video_decoders/opencv.py:ro" --entrypoint /study/ipc/.venv/bin/python local/omni-profile:cu132-vllm035 -u /study/direct-http/verify.py >direct-http/verify.log 2>direct-http/verify.stderr

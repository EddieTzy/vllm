set -e
cd q3vl-profile/latest
sudo docker run --rm --network none -e VLLM_PLUGINS= -e OMP_NUM_THREADS=2 -e VLLM_MEDIA_LOADING_THREAD_COUNT=2 -e PYTHONPATH=/l/pkg:/l/deps:/l/testdeps -e HF_HUB_OFFLINE=1 -v "$PWD:/l" -w /l -v "$PWD/candidate.py:/l/pkg/vllm/multimodal/video_decoders/opencv.py:ro" --entrypoint python local/omni-profile:cu132-vllm035 -m pytest -q tests/multimodal/test_video.py tests/multimodal/media/test_video.py -k 'opencv or edit_list or broken_frames or video_request_budget' --disable-warnings >fulltest.log 2>&1

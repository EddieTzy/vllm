set -e
cd q3vl-profile/latest
sudo docker run --rm --network none -e VLLM_PLUGINS= -e OMP_NUM_THREADS=2 -e VLLM_MEDIA_LOADING_THREAD_COUNT=2 -e PYTHONPATH=/l/pkg:/l/deps:/l/testdeps -e HF_HUB_OFFLINE=1 -v "$PWD:/l" -v "$PWD/sparse_mla_attention.py:/l/pkg/vllm/model_executor/layers/attention/sparse_mla_attention.py:ro" -w /l -v "$PWD/candidate.py:/l/pkg/vllm/multimodal/video_decoders/opencv.py:ro" --entrypoint python local/omni-profile:cu132-vllm035 -m pytest -q tests/multimodal/test_video.py -k 'opencv_mp4 or edit_list or broken_frames' --disable-warnings >latest.log 2>&1

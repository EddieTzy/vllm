set -eu
rev=a6768a2ac6de2f22e2f4e48140feda967ecb6cac
src=https://raw.githubusercontent.com/vllm-project/vllm/$rev
curl -fsSL "$src/vllm/multimodal/video_decoders/opencv.py" >opencv.py
curl -fsSL "$src/tests/multimodal/utils.py" >up_utils.py
curl -fsSL "$src/tests/multimodal/assets/corrupted.mp4" >corrupted.mp4
patch -o opencv_b.py opencv.py <probe.patch
python make.py
sudo docker run --rm --entrypoint cat local/omni-profile:cu132-vllm035 /usr/local/lib/python3.12/dist-packages/vllm/multimodal/video_decoders/base.py >base.py
sed -i '/    def __call__(self, num_bytes/i\    @staticmethod\n    def current():\n        return _sampled_frames_charge.get()\n' base.py

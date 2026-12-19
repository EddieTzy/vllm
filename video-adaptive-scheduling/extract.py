import gc
import json
from pathlib import Path

import torch
from vllm.config import ModelConfig
from vllm.multimodal import MULTIMODAL_REGISTRY
from vllm.multimodal.video import Qwen3VLVideoBackend as Video


def main():
    assert not torch.cuda.is_available()
    p = MULTIMODAL_REGISTRY.create_processor(ModelConfig(model="/study/model"))
    pool = Path("/study/field/clips")

    def read(clips):
        prompt = (
            "<|im_start|>user\n"
            + "<|vision_start|><|video_pad|><|vision_end|>" * len(clips)
            + "Compare what happens across the clips. Include relevant differences in order.<|im_end|>\n<|im_start|>assistant\n"
        )
        videos = [Video.load_bytes((pool / f).read_bytes()) for f in clips]
        out = p(
            prompt,
            mm_items=p.info.parse_mm_data({"video": videos}),
            hf_processor_mm_kwargs={},
        )
        ranges = out["mm_placeholders"]["video"]
        assert len(ranges) == len(clips)
        m = []
        for name, pos, h in zip(clips, ranges, out["mm_hashes"]["video"]):
            m.append(
                [
                    name,
                    h,
                    pos.offset,
                    pos.length,
                    pos.get_num_embeds(),
                    pos.extract_embeds_range(),
                ]
            )
        print(json.dumps(dict(clips=clips, n=len(out["prompt_token_ids"]), items=m)))

    for row in [
        ["p854008.mp4", "p854925.mp4"],
        ["p853919.mp4", "Moments01.mp4", "p856356.mp4"],
        ["Moments03.mp4", "p3752531.mp4"],
        ["p857251.mp4", "p857251.mp4"],
        ["p3015493.mp4", "p857134.mp4", "p854008.mp4"],
        ["Moments10.mp4", "Moments09.mp4", "Moments04.mp4"],
        ["Moments01.mp4"],
        ["p854008.mp4"],
        ["p857136.mp4"],
        ["p856356.mp4", "p854925.mp4"],
        ["p3752531.mp4", "Moments03.mp4"],
        ["Moments01.mp4", "p854008.mp4", "Moments10.mp4"],
    ]:
        read(row)
        gc.collect()
    assert not torch.cuda.is_initialized()


if __name__ == "__main__":
    main()

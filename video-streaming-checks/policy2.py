"""Experimental variant only: separate expensive successive video encoding steps."""
from pathlib import Path
src=Path('schedule_1.py').read_text()
mark='        def video_chunk(req, tokens):\n'
assert src.count(mark)==1
src=src.replace(mark,'''        # Reuse the scheduler's defer_prefills path for one decode step.
        if limit_video and getattr(self, "_after_large_video", False):
            defer_prefills = True

'''+mark)
mark='        if hold is not None:\n            hold.on_scheduled'
assert src.count(mark)==1
src=src.replace(mark,'''        self._after_large_video = any(
            self.requests[rid].mm_features[i].modality == "video"
            and self.requests[rid].get_num_encoder_embeds(i) >= 1024
            for rid, indices in scheduled_encoder_inputs.items() for i in indices
        )
'''+mark)
compile(src,'scheduler','exec')
Path('schedule_2.py').write_text(src)

"""Leave continuation chunks alone, space out fresh large video admissions during decode."""
from pathlib import Path
src=Path('schedule_3.py').read_text()
entry='                other = sum(t for t in num_scheduled_tokens.values() if t > 1)'
assert src.count(entry)==1
src=src.replace(entry,'''                if (not req.is_prefill_chunk
                        and self.current_step < getattr(self, "_next_heavy_video_step", 0)
                        and any(m.modality == "video" and req.get_num_encoder_embeds(i) >= 1024
                                for i,m in enumerate(req.mm_features))):
                    return 0
'''+entry)
mark='        if hold is not None:\n            hold.on_scheduled'
assert src.count(mark)==1
src=src.replace(mark,'''        if any(
            self.requests[rid].mm_features[i].modality == "video"
            and self.requests[rid].get_num_encoder_embeds(i) >= 1024
            for rid, indices in scheduled_encoder_inputs.items() for i in indices
        ):
            self._next_heavy_video_step = self.current_step + 3
'''+mark)
compile(src,'scheduler','exec')
Path('schedule_4.py').write_text(src)

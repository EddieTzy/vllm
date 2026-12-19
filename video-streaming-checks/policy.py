"""Generate an experiment-only scheduler overlay. Never apply this to the IPC patch."""
from pathlib import Path
src=Path('../ipc-src/vllm/v1/core/sched/scheduler.py').read_text()
key='        # First, schedule the RUNNING requests.\n'
assert src.count(key)==1
guard='''        # Diagnostic only. Limit the sum of video prefill chunks while decoding.
        limit_video = (
            self.scheduler_config.enable_chunked_prefill
            and not self.scheduler_config.disable_chunked_mm_input
            and not long_prefill_token_threshold
            and any(not r.is_prefill_chunk for r in self.running)
        )

        def video_chunk(req, tokens):
            if (limit_video and tokens > 1
                    and any(m.modality == "video" for m in req.mm_features)):
                other = sum(t for t in num_scheduled_tokens.values() if t > 1)
                return min(tokens, max(0, 1024 - other))
            return tokens

'''
src=src.replace(key,guard+key)
for indent in [12,20]:
    space=' '*indent
    mark='\n'+space+'if request.has_encoder_inputs:\n'
    v=src.index(mark,src.index(key))
    new=mark+space+'    num_new_tokens = video_chunk(request, num_new_tokens)\n'
    src=src[:v]+src[v:].replace(mark,new,1)
compile(src,'scheduler','exec')
Path('schedule_1.py').write_text(src)

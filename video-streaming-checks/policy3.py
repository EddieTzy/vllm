"""Keep the normal follow-up chunk size for an already admitted video prefill."""
from pathlib import Path
src=Path('schedule_1.py').read_text()
entry='                return min(tokens, max(0, 1024 - other))'
assert src.count(entry)==1
src=src.replace(entry,'''                # Single-video replay only. After the first chunk the encoder
                # is normally cached for this request.
                if req.is_prefill_chunk and other == 0:
                    return tokens
'''+entry)
compile(src,'scheduler','exec')
Path('schedule_3.py').write_text(src)

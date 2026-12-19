from pathlib import Path
p=Path('opencv_b.py').read_text().replace('if original_fps > 0 and _has_complete_mp4_timeline(data, total_frames_num):','''import os
        enabled = os.path.exists("/code/B")
        if enabled and original_fps > 0 and _has_complete_mp4_timeline(data, total_frames_num):
            print("FAST_TIMELINE", total_frames_num, flush=True)''')
Path('instrumented.py').write_text(p)

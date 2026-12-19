import time,hashlib,cv2,inspect,textwrap
from pathlib import Path
from vllm.multimodal.video_decoders.opencv import OpenCVVideoBackendMixin as M
from vllm.multimodal.video import Qwen3VLVideoBackend as V
src=textwrap.dedent(inspect.getsource(M._read_frames_no_recovery))
ns={}
exec(src.replace('i = 0','scratch = None\n    i = 0',1).replace('ret, frame = cap.retrieve()','ret, frame = cap.retrieve(scratch)').replace('frames[i] = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)','scratch = frame\n                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB, dst=frames[i])\n                if not np.shares_memory(rgb, frames[i]): frames[i] = rgb'),M._read_frames_no_recovery.__globals__,ns)
orig=M._read_frames_no_recovery
meta=M.get_video_metadata
def timer(*a,**kw):
    global mt
    start=time.perf_counter();out=meta(*a,**kw);mt=time.perf_counter()-start;return out
M.get_video_metadata=staticmethod(timer)
for f in ['sample_demo_1.mp4','pedestrians.avi','draw.mp4']:
    data=Path('/study/media/'+f).read_bytes()
    ref=None
    for mode in 'ABABBAABBA':
        M._read_frames_no_recovery=orig if mode=='A' else ns['_read_frames_no_recovery']
        t=time.perf_counter()
        out,info=V.load_bytes(data,fps=2)
        ms=1000*(time.perf_counter()-t)
        h=hashlib.sha256(out).hexdigest()
        if ref is None:ref=h,info
        assert ref==(h,info)
        print('ROW',f,mode,round(ms,2),round(mt*1000,2),h[:10],out.shape)
        del out

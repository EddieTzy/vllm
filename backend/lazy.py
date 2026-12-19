from pathlib import Path
import cv2,time,hashlib
from vllm.multimodal.video import Qwen3VLVideoBackend as V
from vllm.multimodal.video_decoders.opencv import OpenCVVideoBackendMixin as M,VideoSourceMetadata
original=M.get_video_metadata
def load(data,mode):
    header=[]
    def meta(data,*,cap):
        n=int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps=cap.get(cv2.CAP_PROP_FPS)
        if n>1 and fps>0:
            header.append(n)
            return VideoSourceMetadata(n,fps,n/fps)
        return original(data,cap=cap)
    if mode=='B':M.get_video_metadata=staticmethod(meta)
    try:out,m=V.load_bytes(data,fps=2)
    finally:M.get_video_metadata=staticmethod(original)
    if header and header[0]-1 not in m['frames_indices']:
        del out
        return *V.load_bytes(data,fps=2),True
    return out,m,False
for f in ['trimmed.mp4','sample_demo_1.mp4','pedestrians.avi','draw.mp4']:
    data=Path('/study/media/'+f).read_bytes()
    ref=None
    for mode in 'ABABBAABBA':
        t=time.perf_counter()
        out,info,retry=load(data,mode)
        ms=1000*(time.perf_counter()-t)
        h=hashlib.sha256(out).hexdigest()
        if ref is None:ref=h,info
        assert ref==(h,info),(f,ref[1],info)
        print('ROW',f,mode,round(ms,2),retry,h[:10],out.shape,info['total_num_frames'])
        del out

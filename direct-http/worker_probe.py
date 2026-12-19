from pathlib import Path
import hashlib,json,resource,os,time,mmap
def work(m,d):
    from vllm.multimodal.video_decoders import opencv,transport_b,VideoTargetMetadata
    from vllm.multimodal.video import Qwen3VLVideoBackend as V
    lib=opencv if m=='C' else transport_b
    x,*rest=lib._decode_opencv_worker(V,d,VideoTargetMetadata(-1,2,300),{})
    import numpy as np
    if m=='C':
        buf=lib._target.get()
        assert buf is not None and np.shares_memory(x,np.frombuffer(buf,dtype=np.uint8))
    return x,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
def main():
    from vllm.multimodal.video_decoders import opencv,transport_b,SampledFramesCharge,charging_sampled_frames
    ref={r["file"]:r for r in (json.loads(l[4:]) for l in Path("/study/latest/pixels.log").read_text().splitlines() if l.startswith("ROW "))}
    files=['draw.mp4','pedestrians.avi','Big_Buck_Bunny_720_10s_10MB.mp4']
    for j,m in enumerate('BCCBBC'):
        lib=opencv if m=='C' else transport_b
        for f in files:
            d=Path('/study/media',f).read_bytes()
            charges=[]
            with charging_sampled_frames(SampledFramesCharge(charges.append)):
                t=time.monotonic()
                x,peak=lib._run_in_opencv_decode_process(work,m,d)
                elapsed=time.monotonic()-t
            assert isinstance(x.base,mmap.mmap) and charges==[x.nbytes]
            assert hashlib.sha256(x).hexdigest()==ref[f]['pixel']
            print(j,m,f,round(elapsed*1000,2),round(peak/1024,2),flush=True)
            del x
if __name__=='__main__':main()

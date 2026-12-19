from time import perf_counter as now,sleep
from pathlib import Path
import json,hashlib,concurrent.futures as cf
def work(f,m,data):
    import vllm.multimodal.video_decoders.opencv as a
    import vllm.multimodal.video_decoders.opencv_b as b
    from vllm.multimodal.video_decoders import VideoTargetMetadata
    from vllm.multimodal.video import Qwen3VLVideoBackend as V
    t=now()
    arr,*other=(a if m=='A' else b)._decode_opencv_worker(V,data,VideoTargetMetadata(-1,2,300),{})
    return arr,t,now()
def main():
    from vllm.multimodal.video_decoders import opencv as a, SampledFramesCharge,charging_sampled_frames
    def req(f,m,start,delay):
        data=Path('/study/media',f).read_bytes()
        sleep(max(0,start+delay/1000-now()))
        charge=[]
        with charging_sampled_frames(SampledFramesCharge(charge.append)):
            t=now()
            x,u,v=a._run_in_opencv_decode_process(work,f,m,data)
            w=now()
        assert charge==[x.nbytes]
        print('ROW',j,m,f,x.nbytes,*[round((z-start)*1000,2) for z in [t,u,v,w]],hashlib.sha256(x).hexdigest(),flush=True)
    with cf.ThreadPoolExecutor(4) as pool:
        for j,m in enumerate('WABBA'):
            sched=[('Moments01.mp4',0)]*4 if m=='W' else schedule
            start=now()+0.1
            for fut in [pool.submit(req,f,m,start,d) for f,d in sched]:fut.result()
if __name__=='__main__':
    schedule=[('draw.mp4',0),('sample_demo_1.mp4',1540),('ssv215.webm',1690),('Moments12.mp4',1870)]
    main()

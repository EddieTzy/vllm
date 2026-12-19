from time import perf_counter as now,sleep
from pathlib import Path
import json,hashlib,concurrent.futures as cf
def work(f,m,data):
    import vllm.multimodal.video_decoders.opencv as a
    import vllm.multimodal.video_decoders.opencv_b as b
    from vllm.multimodal.video_decoders import VideoTargetMetadata
    from vllm.multimodal.video import Qwen3VLVideoBackend as V
    t=now()
    arr,*other=(a)._decode_opencv_worker(V,data,VideoTargetMetadata(-1,2,300),{})
    v=now()
    if m=='M' and arr.nbytes>=32*1024*1024:
        import os,mmap
        from multiprocessing.reduction import DupFd
        fd=os.memfd_create("profile-rgb")
        try:
            os.ftruncate(fd,arr.nbytes)
            with mmap.mmap(fd,arr.nbytes) as buf:
                buf.write(memoryview(arr).cast("B"))
            return (DupFd(fd),arr.shape),t,v
        finally:os.close(fd)
    return arr,t,v
def main():
    from vllm.multimodal.video_decoders import opencv as a, SampledFramesCharge,charging_sampled_frames
    def req(f,m,start,delay):
        data=Path('/study/media',f).read_bytes()
        sleep(max(0,start+delay/1000-now()))
        charge=[]
        with charging_sampled_frames(SampledFramesCharge(charge.append)):
            t=now()
            x,u,v=a._run_in_opencv_decode_process(work,f,m,data)
            if isinstance(x,tuple):
                import os,mmap,numpy as np
                handle,shape=x
                fd=handle.detach()
                try:
                    assert os.fstat(fd).st_size==charge[0]
                    with mmap.mmap(fd,0,access=mmap.ACCESS_READ) as buf:
                        x=np.ndarray(shape,dtype=np.uint8,buffer=buf).copy()
                finally:os.close(fd)
            w=now()
        assert charge==[x.nbytes]
        print('ROW',j,m,f,x.nbytes,*[round((z-start)*1000,2) for z in [t,u,v,w]],hashlib.sha256(x).hexdigest(),flush=True)
    with cf.ThreadPoolExecutor(4) as pool:
        for j,m in enumerate('WAMMAAMMAAMMA'):
            sched=[('Moments01.mp4',0)]*4 if m=='W' else [(f,d+([0,650,1000][(j-1)//4] if d else 0)) for f,d in schedule]
            start=now()+0.1
            for fut in [pool.submit(req,f,m,start,d) for f,d in sched]:fut.result()
if __name__=='__main__':
    schedule=[('draw.mp4',0),('sample_demo_1.mp4',1498),('ssv215.webm',1648),('Moments12.mp4',1830)]
    main()

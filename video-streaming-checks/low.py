"""Check containment and ownership on the Linux worker path."""
import asyncio, concurrent.futures, gc, hashlib, mmap, os, resource, sys, threading
from pathlib import Path

def handles():
    hits=[]
    for f in Path('/proc/self/fd').glob('*'):
        try:
            if 'memfd:vllm-video' in os.readlink(f):
                hits.append(int(f.name))
        except FileNotFoundError:
            pass
    return hits

def crash():
    from vllm.multimodal.video_decoders import charge_sampled_frames
    charge_sampled_frames(1,4096,4096)
    os._exit(1)

def main():
    from vllm.multimodal.video_decoders import opencv as op,VideoTargetMetadata,SampledFramesCharge,charging_sampled_frames
    from vllm.multimodal.video import Qwen3VLVideoBackend as V
    print(sys.version)
    base=Path('/study/field')
    refs={t[1]:(int(t[2]),t[4]) for x in (base/'pixels.log').read_text().splitlines() if (t:=x.split())[0]=='MATCH'}
    names=['p857195.mp4','p3135811.mp4','Moments02.mp4','Big_Buck_Bunny_720_10s_10MB.mp4']
    files=[(base/'clips'/n).read_bytes() for n in names]
    def run(i=0,before=None):
        q=[]
        def approved(n):
            q.append(n)
            if before:before()
        with charging_sampled_frames(SampledFramesCharge(approved)):
            f,*_=op.decode_opencv(V,files[i],VideoTargetMetadata(-1,2,300),{})
        size,pixel=refs[names[i]]
        assert hashlib.sha256(f).hexdigest()==pixel and q==[size]==[f.nbytes]
        return f
    def clean():
        gc.collect()
        assert not handles()
        assert 'memfd:vllm-video' not in Path('/proc/self/maps').read_text()
    run()
    old=resource.getrlimit(resource.RLIMIT_NOFILE)
    for free in [0,1,2,3,4]:
        fillers=[]
        def limit():
            import errno
            resource.setrlimit(resource.RLIMIT_NOFILE,(96,old[1]))
            try:
                while True:fillers.append(os.open("/dev/null",os.O_RDONLY))
            except OSError as err:assert err.errno==errno.EMFILE
            for _ in range(free):os.close(fillers.pop())
        try:
            r=run(before=limit)
            print("FD headroom",free,"RGB exact mapped",isinstance(r.base,mmap.mmap))
            del r
        except Exception as e:print("FD headroom",free,type(e).__name__,str(e)[:150])
        finally:
            resource.setrlimit(resource.RLIMIT_NOFILE,old)
            for i in fillers:os.close(i)
        clean()
        run()
        clean()
    print('valid retries after descriptor pressure OK')

if __name__=='__main__':main()

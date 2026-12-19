from pathlib import Path
import json,hashlib,os,mmap,gc
def abort_mid_write():
    import resource
    from vllm.multimodal.video_decoders import opencv as op
    resource.setrlimit(resource.RLIMIT_CORE, (0,0))
    op.charge_sampled_frames(1,4096,4096)
    buf=op._target.get()
    assert buf is not None
    buf[:4]=b"test"
    os.abort()

def main():
    from vllm.multimodal.video_decoders import opencv as op,VideoTargetMetadata,SampledFramesCharge,charging_sampled_frames
    from vllm.multimodal.video import Qwen3VLVideoBackend as V
    ref={r["file"]:r for r in (json.loads(l[4:]) for l in Path("/study/latest/pixels.log").read_text().splitlines() if l.startswith("ROW "))}
    def run(f,deny=False):
        charges=[]
        def charge(n):
            if deny:raise ValueError('over budget')
            charges.append(n)
        with charging_sampled_frames(SampledFramesCharge(charge)):
            x,src,w,g=op.decode_opencv(V,f.read_bytes(),VideoTargetMetadata(-1,2,300),{})
        assert charges==[x.nbytes]==ref[f.name]["bytes"]
        assert hashlib.sha256(x).hexdigest()==ref[f.name]["pixel"],f
        assert isinstance(x.base,mmap.mmap)==(x.nbytes>=op._MIN_SHARED_FRAME_BYTES)
        return x.nbytes
    def mappings():
        gc.collect()
        return sum('memfd:vllm-video' in l for l in open('/proc/self/maps'))
    root=Path('/study/media')
    fs=sorted(p for p in root.iterdir() if p.suffix in ('.mp4','.avi','.webm') and p.name not in ['trimmed.mp4','Cooking_cake.mp4','karate.mp4'])
    assert len(fs)==46
    parent=os.getpid()
    accepted=[]
    try:
        with charging_sampled_frames(SampledFramesCharge(accepted.append)):
            op._run_in_opencv_decode_process(abort_mid_write)
    except ValueError as e:
        assert 'terminated unexpectedly' in str(e)
        assert accepted==[4096*4096*3]
        assert os.getpid()==parent and mappings()==0
        assert not any('memfd:vllm-video' in os.readlink(f) for f in Path('/proc/self/fd').glob('*') if f.exists())
        print("mid-write worker abort contained, no parent memfd/mapping retained")
    else:raise AssertionError
    print("recovered",run(root/'draw.mp4'))
    op._MIN_SHARED_FRAME_BYTES=1
    for f in fs:
        print(f.name,run(f),flush=True)
    for _ in range(3):
        try:run(root/'draw.mp4',True)
        except ValueError as e:assert str(e)=='over budget'
        else:raise AssertionError
        run(root/'Big_Buck_Bunny_720_10s_10MB.mp4')
        assert mappings()==0
    print('46/46 RGB and budgets matched. 3 denials followed by mapped decode OK, no retained frame mappings.')
if __name__=='__main__':main()

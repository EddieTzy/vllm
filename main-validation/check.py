import time,hashlib,json,random
from pathlib import Path
def main():
    from vllm.multimodal.video_decoders import opencv as A,opencv_b as B,VideoTargetMetadata, SampledFramesCharge,charging_sampled_frames
    from vllm.multimodal.video import Qwen3VLVideoBackend as V
    target=VideoTargetMetadata(-1,2,300)
    root=Path('/study/media')
    def run(mode,d,deny=False):
        charges=[]
        def charge(x):
            if deny:raise ValueError('over budget')
            charges.append(x)
        t=time.perf_counter()
        with charging_sampled_frames(SampledFramesCharge(charge)):
            arr,src,want,got=(A if mode=='A' else B).decode_opencv(V,d,target,{})
        dt=round(1000*(time.perf_counter()-t),2)
        assert charges==[arr.nbytes],(charges,arr.shape)
        return (src,want,got,hashlib.sha256(arr).hexdigest(),charges),dt
    d=(root/'sample_demo_1.mp4').read_bytes()
    for m in 'AB':
        run(m,d)
        try:run(m,d,True)
        except ValueError as e:assert str(e)=='over budget'
        else:raise AssertionError
    print('BUDGET OK')
    files=sorted(p for p in root.iterdir() if p.suffix in ('.avi','.mp4','.webm') and p.name not in ['Cooking_cake.mp4','karate.mp4'])
    files.extend(sorted(Path("/study/edges").glob("*.mp4")))
    random.Random(173).shuffle(files)
    for j,f in enumerate(files):
        d=f.read_bytes()
        ref=None
        results={'A':[],'B':[]}
        for mode in "AB":
            r,dt=run(mode,d)
            results[mode].append(dt)
            if ref is None:ref=r
            assert r==ref,f.name
        print('ROW',json.dumps(dict(file=f.name,fast=B._has_complete_mp4_timeline(d,ref[0][0]),info=ref[0],pixel=ref[3],bytes=ref[4],**results)))
if __name__=='__main__':main()

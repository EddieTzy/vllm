import hashlib,mmap,json
from pathlib import Path
def main():
    from vllm.multimodal.video_decoders import opencv,transport_b,VideoTargetMetadata,SampledFramesCharge,charging_sampled_frames
    from vllm.multimodal.video import Qwen3VLVideoBackend as V
    def decode(lib,d):
        charges=[]
        with charging_sampled_frames(SampledFramesCharge(charges.append)):
            frames,src,want,got=lib.decode_opencv(V,d,VideoTargetMetadata(-1,2,300),{})
        assert charges==[frames.nbytes]
        return (frames.shape,src,want,got,hashlib.sha256(frames).hexdigest(),frames.nbytes),isinstance(frames.base,mmap.mmap)
    fs=sorted({x['clip'] for g in json.load(open('plan.json'))[2:] for x in g['requests']})
    assert len(fs)==68
    for f in fs:
        d=Path('clips',f).read_bytes()
        a,_=decode(opencv,d);b,mapped=decode(transport_b,d)
        assert a==b and mapped==(b[-1]>=32*1024**2),f
        print('MATCH',f,b[-1],mapped,b[-2],hashlib.sha256(d).hexdigest(),flush=True)
if __name__=='__main__':main()

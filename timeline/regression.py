import io,ast
import numpy as np
from pathlib import Path
def main():
    from vllm.multimodal.video_decoders import opencv as A, opencv_b as B, VideoTargetMetadata
    from vllm.multimodal.video import VideoBackend as V, Qwen3VLVideoBackend as Q
    node=ast.parse(Path('up_utils.py').read_text())
    for n in node.body:
        if isinstance(n,ast.FunctionDef) and n.name in ['create_long_gop_video','create_edit_list_trimmed_video']:
            exec(ast.unparse(n),globals())
    t=VideoTargetMetadata(-1,-1,300)
    for name,data in [('edit',create_edit_list_trimmed_video()[0]),('corrupted',Path('/study/corrupted.mp4').read_bytes())]:
        ref=None
        for mod in [A,B]:
            arr,src,want,got=mod.decode_opencv(V,data,t,{})
            print(name,mod.__name__,len(arr),src,flush=True)
            assert len(arr)==len(got)
            if name=='edit':
                assert len(arr)==src.total_frames_num==30
                green=arr[...,1].mean((1,2))
                assert abs(green[0]-60)<=5 and abs(green[-1]-89)<=5
            else:assert len(arr)<src.total_frames_num
            if ref is None:ref=arr,src,want,got
            else:assert np.array_equal(ref[0],arr) and ref[1:]==(src,want,got)
    print('PASS')
if __name__=='__main__':main()

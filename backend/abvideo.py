import time,torch,vllm,json,os
from pathlib import Path
from torch.profiler import profile,record_function
from vllm import LLM,SamplingParams
llm=LLM(model='/study/model',max_model_len=32768,max_num_seqs=4,gpu_memory_utilization=.72,allowed_local_media_path='/study/media',limit_mm_per_prompt={'image':1,'video':1},media_io_kwargs={'video':{'num_frames':-1,'fps':2}},enable_prefix_caching=False,mm_processor_cache_gb=0,disable_log_stats=False)
from vllm.model_executor.models import qwen3_vl as q,qwen2_5_vl as v
from vllm.v1.worker.gpu.model_runner import GPUModelRunner
def mark(cls,method,name):
    f=getattr(cls,method)
    def run(self,*a,**k):
        with record_function(name):return f(self,*a,**k)
    setattr(cls,method,run)
mark(q.Qwen3VLForConditionalGeneration,'embed_multimodal','VISION')
mark(v.Qwen2_5_VisionAttention,'forward','VATTN')
mark(q.Qwen3_VisionMLP,'forward','VMLP')
mark(GPUModelRunner,'execute_model','STEP')
mark(q.Qwen3VLMultiModalProcessor,'apply','PROCESS')
files=['coco_sample.png','cars.jpg','bee.jpg','sample_demo_1.mp4','draw.mp4','pedestrians.avi']
from vllm.v1.metrics.stats import IterationStats
orig=IterationStats.update_from_output
def take(self,*a,**kw):
    global fresh
    out=orig(self,*a,**kw)
    if fresh and self.num_generation_tokens:
        print('FIRST',round(1000*(time.perf_counter()-start),3))
        fresh=False
    return out
IterationStats.update_from_output=take
from vllm.multimodal.media.video import VideoMediaIO
from vllm.multimodal.media.image import ImageMediaIO
def timer(cls,method,name):
    f=getattr(cls,method)
    def run(self,*a,**k):
        t=time.perf_counter()
        out=f(self,*a,**k)
        print('TIMING',name,round(1000*(time.perf_counter()-t),3),flush=True)
        return out
    setattr(cls,method,run)
timer(VideoMediaIO,'load_file','video')
timer(ImageMediaIO,'load_file','image')
timer(q.Qwen3VLMultiModalProcessor,'apply','proc')
timer(q.Qwen3VLMultiModalProcessor,'_apply_hf_processor_main','hf')
def req(i,phase,n):
    fn=files[i]
    key='image_url' if i<3 else 'video_url'
    msg=[dict(role='user',content=[{'type':key,key:{'url':'file:///study/media/'+fn}},dict(type='text',text='Describe the scene and any actions you see in one concise sentence.')])]
    t=time.perf_counter()
    global fresh,start
    fresh=True;start=t
    ans=llm.chat(msg,sampling_params=SamplingParams(temperature=0,max_tokens=n),use_tqdm=False)[0]
    dt=time.perf_counter()-t
    m=ans.metrics
    print('RESULT',phase,fn,len(ans.prompt_token_ids),len(ans.outputs[0].token_ids),round(dt*1000,2),m,repr(ans.outputs[0].text),flush=True)
import cv2
from vllm.multimodal.video_decoders.opencv import OpenCVVideoBackendMixin as M,VideoSourceMetadata
original=M.get_video_metadata
original_load=VideoMediaIO.load_bytes
def probe(self,data):
    header=[]
    def meta(data,*,cap):
        n=int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps=cap.get(cv2.CAP_PROP_FPS)
        if n>1 and fps>0:
            header.append(n)
            return VideoSourceMetadata(n,fps,n/fps)
        return original(data,cap=cap)
    if mode=='B':M.get_video_metadata=staticmethod(meta)
    try:out=original_load(self,data)
    finally:M.get_video_metadata=staticmethod(original)
    if header and header[0]-1 not in out.media[1]['frames_indices']:
        del out
        return original_load(self,data)
    print('PATH',mode,self.video_loader,header)
    return out
VideoMediaIO.load_bytes=probe
mode='A'
for i in [3,4,5]:req(i,'warm',3)
for j,mode in enumerate('ABBA'):
    for i in [[3,4,5],[5,4,3],[4,3,5],[5,3,4]][j]:req(i,mode+str(j),64)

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
from vllm.model_executor.layers.attention.mm_encoder_attention import MMEncoderAttention
fn=MMEncoderAttention._forward_fa
def grab(self,*args,**kw):
    global count
    out=fn(self,*args,**kw)
    count+=1
    if count==14:
        print('CAP',i, self.scale,self._fa_version,[x.shape for x in args],args[3].tolist(),flush=True)
        torch.save((args,out,self.scale,self._fa_version),f'/study/qkv{i}.pt')
    return out
MMEncoderAttention._forward_fa=grab
for i in range(6):
    count=0
    req(i,'capture',2)
    print('COUNT',count)

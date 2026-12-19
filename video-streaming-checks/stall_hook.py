import time,os,threading,functools,asyncio
def now():return time.monotonic_ns()/1e6
log=open('/study/guard/'+os.environ['TRACE_RUN']+'.trace','a',buffering=1)
def emit(name,t,e,x=''):
    print(name,round(t,3),round(e,3),os.getpid(),threading.get_native_id(),x,file=log)
pending=[]
started=False
def watch(cls,name):
    orig=getattr(cls,name)
    @functools.wraps(orig)
    def measured(self,*a,**kw):
        global started
        info=''
        if name=='process_outputs' and not started:
            started=True
            loop=asyncio.get_running_loop()
            def beat(t):
                n=now()
                if n-t>30:emit('loop',t,n)
                loop.call_later(.01,beat,n)
            beat(now())
        if name=='execute_model':
            s=a[0] if a else kw['scheduler_output']
            emit("encoder_inputs",now(),now(),len(s.scheduled_encoder_inputs)) if s.scheduled_encoder_inputs else None
            info=str(list(s.num_scheduled_tokens.values())).replace(' ','')
            while pending and pending[0][2].query():
                u,left,right=pending.pop(0)
                emit('encoder_gpu_elapsed',u,now(),left.elapsed_time(right))
        if name=='execute_mm_encoder':
            import torch
            left,right=torch.cuda.Event(enable_timing=True),torch.cuda.Event(enable_timing=True)
            left.record()
        t=now()
        v=orig(self,*a,**kw)
        e=now()
        if name=='execute_mm_encoder':
            right.record()
            pending.append((t,left,right))
        if name!='_process_engine_step' or e-t>.05:emit(name,t,e,info)
        return v
    setattr(cls,name,measured)

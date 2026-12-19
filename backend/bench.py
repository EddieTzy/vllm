import torch,statistics,traceback
from vllm.model_executor.layers.attention.mm_encoder_attention import MMEncoderAttention as MM, AttentionBackendEnum as B
from vllm.v1.attention.ops.vit_attn_wrappers import vit_flash_attn_wrapper,vit_torch_sdpa_wrapper,vit_triton_attn_wrapper
torch.backends.cuda.enable_math_sdp(False)
@torch.inference_mode()
def test(i):
    (q,k,v,cu,mx),ref,s,ver=torch.load('/study/qkv%d.pt'%i,weights_only=True)
    print('CASE',i,q.shape,v.stride(),cu.numel(),mx,ver)
    base=dict(q=q,k=k,v=v,scale=s,cu_seqlens=cu)
    fns={'fa':lambda:vit_flash_attn_wrapper(**base,batch_size=1,is_rocm_aiter=False,fa_version=ver,max_seqlen=mx),
    'sdpa':lambda:vit_torch_sdpa_wrapper(**base,enable_gqa=False),
    'triton':lambda:vit_triton_attn_wrapper(**base,batch_size=1,max_seqlen=mx)}
    lens=cu.diff()
    if lens.min()==lens.max():
        pack=[x.view(len(lens),-1,*x.shape[2:]).transpose(1,2) for x in (q,k,v)]
        def dense(backend):
            with torch.nn.attention.sdpa_kernel(getattr(torch.nn.attention.SDPBackend,backend)):
                return torch.nn.functional.scaled_dot_product_attention(*pack,scale=s).transpose(1,2).contiguous().view_as(q)
        for name in ['FLASH_ATTENTION','CUDNN_ATTENTION','EFFICIENT_ATTENTION']:
            fns[name]=lambda n=name:dense(n)
    fi=B.FLASHINFER
    cpu=cu.cpu().numpy()
    class Proxy:fp8_enabled=False;scale=s
    try:
        offs=MM.maybe_recompute_cu_seqlens(fi,cpu,1152,1,q.device)
        lengths=MM.maybe_compute_seq_lens(fi,cpu,q.device)
        maxfi=torch.tensor(MM.compute_max_seqlen(fi,cpu),dtype=torch.int32)
        fns['fi']=lambda:MM._forward_flashinfer(Proxy(),q,k,v,offs,maxfi,lengths)
    except Exception as e:print('fail fi',str(e)[:100])
    ok={}
    for name,f in fns.items():
        try:
            out=f()
            assert out.shape==ref.shape
            err=float((out.float()-ref.float()).norm()/ref.float().norm())
            print('L2',i,name,err)
            if err<.02:ok[name]=[]
        except Exception as e:print('FAIL',i,name,str(e)[:180])
    for r in range(6):
        for name in list(ok)[::(-1)**r]:
            a,b=torch.cuda.Event(enable_timing=True),torch.cuda.Event(enable_timing=True)
            a.record()
            for _ in range(3):o=fns[name]()
            b.record();b.synchronize()
            ok[name].append(a.elapsed_time(b)/3)
    print('RESULT',i,{n:round(statistics.median(t),4) for n,t in ok.items()})
for i in [0,1,2,3,4,5]:test(i)

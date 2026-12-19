from pathlib import Path
mods={'v1/worker/gpu/mm/encoder_runner':'EncoderRunner.execute_mm_encoder','v1/worker/gpu/model_runner':'GPUModelRunner.execute_model','v1/engine/core':'EngineCoreProc._process_engine_step EngineCore._wait_for_output','v1/engine/output_processor':'OutputProcessor.process_outputs','multimodal/processing/processor':'BaseMultiModalProcessor.apply','multimodal/media/video':'VideoMediaIO.load_bytes'}
args=[]
for path,targets in mods.items():
    f=Path('../ipc-src/vllm')/(path+'.py')
    assert all('class '+t.split('.')[0] in f.read_text() for t in targets.split()),path
    name=path.replace('/','_')+'.py'
    Path(name).write_text(f.read_text()+'\nfrom stall_hook import watch as _watch\n'+''.join('_watch('+t.split('.')[0]+',"'+t.split('.')[1]+'")\n' for t in targets.split()))
    args.append('-v "$PWD/stall/'+name+':/study/ipc/.venv/lib/python3.13/site-packages/vllm/'+path+'.py:ro"')
s=Path('../ipc/launch13').read_text().replace(' --name qvlipc',' -e TRACE_RUN=$RUN -e PYTHONPATH=/study/stall '+' '.join(args)+' --name qvlipc')
Path('launch').write_text(s)

import asyncio,time,random,json,httpx,hashlib
from pathlib import Path
host='http://127.0.0.1:8000'
async def main():
 async with httpx.AsyncClient(base_url=host,timeout=240,trust_env=False) as c:
    for n in range(200):
        try:
            if (await c.get('/health')).is_success:break
        except httpx.HTTPError:pass
        await asyncio.sleep(1)
    else:raise RuntimeError('readiness')
    async def group(label,files,con):
        sem=asyncio.Semaphore(con)
        async def req(f):
            async with sem:
                data=dict(model='/study/model',temperature=0,stream=True,stream_options={'include_usage':True},max_tokens=64,messages=[dict(role='user',content=[dict(type='video_url',video_url=dict(url='file:///study/media/'+f)),dict(type='text',text='Describe the scene and any actions you see in one concise sentence.')])])
                t=time.perf_counter();tt=None;msg='';usage={};times=[]
                async with c.stream('POST','/v1/chat/completions',json=data) as r:
                    if r.status_code!=200:
                        print('ERROR',f, (await r.aread())[:300]);raise RuntimeError
                    async for x in r.aiter_lines():
                        if not x.startswith('data: ') or x.endswith('[DONE]'):continue
                        z=json.loads(x[6:])
                        if 'error' in z:raise RuntimeError(z['error'])
                        if z.get('usage'):usage=z['usage']
                        if z['choices']:
                            new=z['choices'][0]['delta'].get('content')
                            if new:
                                times.append(round((time.perf_counter()-t)*1000,3))
                                if tt is None:tt=times[-1]/1000
                                msg+=new
                assert msg
                print('REQ',label,con,f,round(1000*tt,2),round(1000*(time.perf_counter()-t),2),usage['prompt_tokens'],usage['completion_tokens'],hashlib.sha256(msg.encode()).hexdigest(),round(t*1000,3),json.dumps(times,separators=(",",":")),flush=True)
        t=time.perf_counter()
        await asyncio.gather(*(req(f) for f in files))
        print('GROUP',label,con,len(files),time.perf_counter()-t,flush=True)
    fs=sorted(p.name for p in Path('/study/media').iterdir() if p.suffix in ('.mp4','.avi','.webm') and p.name not in ['trimmed.mp4','Cooking_cake.mp4','karate.mp4'])
    assert len(fs)==46
    for j in range(2):await group('warm', ['Moments01.mp4','Moments03.mp4','ssv202.webm','sample_demo_1.mp4'],4)
    for kind,con,seed in [('mix',1,123)]+[('mix',4,k) for k in (123,125,237,319,401,503,607,709)]:
        seq=[f for f in fs if kind=='mix' or f.endswith('.mp4')]
        random.Random(seed).shuffle(seq)
        await group(kind+str(seed),seq,con)
asyncio.run(main())

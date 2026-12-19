import asyncio,time,random,json,httpx,hashlib
from pathlib import Path
host='http://127.0.0.1:8000'
flag=Path('/code/B')
async def main():
 async with httpx.AsyncClient(base_url=host,timeout=240,trust_env=False) as c:
    for n in range(200):
        try:
            if (await c.get('/health')).is_success:break
        except httpx.HTTPError:pass
        await asyncio.sleep(1)
    else:raise RuntimeError('readiness')
    async def group(label,files,con):
        if label[0]=='B':flag.touch()
        elif flag.exists():flag.rename('/code/inactive')
        sem=asyncio.Semaphore(con)
        async def req(f):
            async with sem:
                data=dict(model='/study/model',temperature=0,stream=True,stream_options={'include_usage':True},max_tokens=64,messages=[dict(role='user',content=[dict(type='video_url',video_url=dict(url='file:///study/media/'+f)),dict(type='text',text='Describe the scene and any actions you see in one concise sentence.')])])
                t=time.perf_counter();tt=None;msg='';usage={}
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
                                if tt is None:tt=time.perf_counter()-t
                                msg+=new
                assert msg
                print('REQ',label,con,f,round(1000*tt,2),round(1000*(time.perf_counter()-t),2),usage['prompt_tokens'],usage['completion_tokens'],hashlib.sha256(msg.encode()).hexdigest(),flush=True)
        t=time.perf_counter()
        await asyncio.gather(*(req(f) for f in files))
        print('GROUP',label,con,len(files),time.perf_counter()-t,flush=True)
    fs=sorted(p.name for p in Path('/study/media').iterdir() if p.suffix in ('.mp4','.avi','.webm') and p.name not in ['trimmed.mp4','Cooking_cake.mp4','karate.mp4'])
    random.Random(123).shuffle(fs)
    for m in ('Aw','Bw'):await group(m,['Moments01.mp4','Moments03.mp4','ssv202.webm','sample_demo_1.mp4'],4)
    for con in [1,4]:
        for m,part in zip(['A0','B1','B2','A3'],[0,0,1,1]):
            await group(m,fs[part::2],con)
asyncio.run(main())

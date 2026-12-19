"""Join client SSE intervals, host engine spans and asynchronous CUDA event durations."""
import json,sys,gzip,statistics as st,collections,math
from pathlib import Path

def process(tag):
    rows=[json.loads(x) for x in Path(tag+'.jsonl').read_text().splitlines()]
    rows=[r for r in rows if r.get('kind') in ('mix','large','small') and not r['error']]
    base=min(x['epoch'] for x in rows)*1000
    events=[];spans=collections.defaultdict(list)
    def add(key,name,t,u,attrs):
        events.append(dict(ph='X',name=name,pid=1,tid=key,ts=round((t-base)*1000),dur=max(1,round((u-t)*1000)),args=attrs))
    for line in Path(tag+'.trace').read_text().splitlines():
        k,t,u,p,th,*info=line.split()
        a,b=float(t),float(u)
        if a<base:continue
        v=info[0] if info else ''
        spans[k].append((a,b,v))
        if k!='encoder_gpu_elapsed':add(k+' '+th,k+' '+v,a,b,dict(pid=p))
    gaps=[]
    for r in rows:
        t=1000*(r['epoch']+r['start'])
        group=r['kind']+str(r['c'])
        label=r['clip']
        prompt=r['usage']['prompt_tokens']
        ts=r['ts']
        add('first text '+str(r['i']),group+' '+label,t,t+ts[0],dict(prompt=prompt))
        for a,b in zip(ts,ts[1:]):
            if b-a>=100:add('stream '+str(r['i']),group+' '+label,t+a,t+b,dict(ms=b-a))
            if b-a>500:gaps.append((group,t+a,t+b,label))
    with gzip.open(tag+'.json.gz','wt',compresslevel=5) as f:json.dump(dict(traceEvents=events),f,separators=(',',':'))
    print(tag,'total',len(rows),'gaps',len(gaps),'affected',len({(g,n) for g,t,u,n in gaps}))
    clusters=[]
    for g,t,u,label in sorted(gaps):
        if clusters and g==clusters[-1][0] and abs(u-clusters[-1][2])<5 and abs(t-clusters[-1][1])<5:
            clusters[-1][-1].append(label)
        else:clusters.append((g,t,u,[label]))
    print('clusters',len(clusters))
    for g,t,u,labels in clusters:
        z=max(min(b,u)-max(a,t) for a,b,_ in spans['_process_engine_step'])
        big=[(round(a-t),json.loads(v)) for a,b,v in spans['execute_model'] if t-500<a<u-20 and sum(json.loads(v))>=700]
        enc=[(round(a-t),round(float(v))) for a,b,v in spans['encoder_gpu_elapsed'] if t-500<a<u-20 and float(v)>80]
        print(g,round(t-base,1),'x'+str(len(labels)),round(u-t),'ms step',round(z),'outputs',sum(t+5<a<u-5 for a,_,_ in spans['process_outputs']),'scheduled',big,'encoder',enc)
    enc=spans['encoder_gpu_elapsed']
    calls=[(a,json.loads(v)) for a,b,v in spans['execute_model']]
    print('encoder >100ms',sum(float(v)>100 for a,b,v in enc),'max',round(max(float(v) for a,b,v in enc)))
    print('large mixed steps',sum(1 for a,work in calls if 1 in work and max(work)>5000))
    cg=Path(tag+'.cg').read_text().splitlines()
    print('graph counts',[l.split('engine=')[0].split('batch=')[-1]+l.split('runtime_mode=')[-1] for l in cg if '_count{' in l and not l.endswith(' 0.0')])
for tag in sys.argv[1:]:process(tag)

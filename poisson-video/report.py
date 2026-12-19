import math,json,statistics as st,sys,csv
from pathlib import Path
from collections import Counter
def p95(x):return sorted(x)[math.ceil(len(x)*.95)-1]
def avg(x):return st.mean(x)
def read(tag):
    groups={};rows={};errors=[]
    for line in Path(tag+'.jsonl').read_text().splitlines():
        if not line.startswith('{'):continue
        x=json.loads(line)
        if 'group' in x:
            groups[x['group'],x['c']]=x
        elif x['kind'] not in ('over','warm'):
            rows[x['kind'],x['c'],x['i']]=x
            if x['error']:errors.append(x['clip'])
    print(tag,len(rows),'errors',errors)
    return groups,rows
def summary(tag,g,r):
    out={}
    for k,c in g:
        if k in ('over','warm'):continue
        q=g[k,c];req=[v for (kind,cap,i),v in r.items() if (kind,cap)==(k,c) and not v['error']]
        if not req:continue
        assert len(req)==q['ok']
        first=[x['ts'][0] for x in req];end=[x['elapsed']*1e3 for x in req]
        waits=[x['queue']*1e3 for x in req]
        post=[max([b-a for a,b in zip(x['ts'],x['ts'][1:])] or [0]) for x in req]
        output=[x['usage']['completion_tokens'] for x in req]
        s=dict(tag=tag,kind=k,cap=c,n=q['n'],ok=q['ok'],peak=q['peak'],active=sum(end)/1000/q['wall'],wall=q['wall'],rps=len(req)/q['wall'],tps=sum(output)/q['wall'],out=sum(output),limit=sum(x['stop']=='length' for x in req),ttft=avg(first),ttft95=p95(first),end=avg(end),end95=p95(end),queue=avg(waits),queue95=p95(waits),arrival_first=avg([x['ts'][0]+1000*(x['start']-x['at']) for x in req]),arrival_end=avg([1000*(x['elapsed']+x['start']-x['at']) for x in req]),gap95=p95(post),gapmax=max(post),gap500=sum(t>500 for t in post))
        out[k,c]=s
    return out
def main(tags):
    data={};bases={}
    for tag in tags:
        g,r=read(tag);data[tag]=summary(tag,g,r)
        ok={k:v for k,v in r.items() if not v['error']}
        if not ok:continue
        print(' clips',len(set(v['clip'] for v in ok.values())),'tokens in/out',*[ (min(v['usage'][key] for v in ok.values()),max(v['usage'][key] for v in ok.values())) for key in ['prompt_tokens','completion_tokens']],'length stops',sum(x['stop']=='length' for x in ok.values()))
        base=bases.get('X' in tag)
        if base:
            both=base.keys()&ok.keys()
            assert all(base[k]['clip']==ok[k]['clip'] and base[k]['at']==ok[k]['at'] for k in both)
            print(' matched prompt lengths and answers vs first',sum(base[k]['usage']['prompt_tokens']==ok[k]['usage']['prompt_tokens'] for k in both),sum(base[k]['answer']==ok[k]['answer'] for k in both),'of',len(both))
        else:bases['X' in tag]=ok
    flat=[v for arm in data.values() for v in arm.values()]
    if not flat:return
    with open('metrics.csv','w') as f:
        w=csv.DictWriter(f,fieldnames=list(flat[0]),lineterminator='\n');w.writeheader()
        for row in flat:w.writerow({k:round(v,4) if isinstance(v,float) else v for k,v in row.items()})
    for a,b in [('AD','BD'),('AT','BT'),('BD','BT'),('AX','BX'),('AXT','BXT'),('BX','BXT')]:
        if a not in data or b not in data:continue
        print(a,b,'cap kind peak mean_active rps change% tps_change% first_ms end_ms queue_ms worst_gap_p95 over500')
        for k in sorted(data[a].keys()&data[b].keys()):
            x,y=data[a][k],data[b][k]
            def pair(key,n=0):
                return '/'.join(f'{v[key]:.{n}f}' for v in (x,y))
            print(k[1],k[0],pair('peak'),pair('active',1),pair('rps',3),*[round((y[t]/x[t]-1)*100,1) for t in ['rps','tps']],*[pair(t) for t in ('ttft','end','queue','gap95','gap500')])
if __name__=='__main__':main(sys.argv[1:])

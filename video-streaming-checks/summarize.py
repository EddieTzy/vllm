"""Summarize each replay. Reuse the Poisson report definitions."""
import sys,csv,statistics,math
from pathlib import Path
sys.path.insert(0,str(Path('../poisson-video') if Path('../poisson-video').is_dir() else Path('../field')))
from report import read,summary,p95
if len(sys.argv) < 2: raise SystemExit("usage: summarize.py [run tags]")
csv_rows=[]; metrics={}; previous={}
for tag in sys.argv[1:]:
    g,r=read(tag)
    res=summary(tag,g,r)
    group='P' if 'P' in tag else 'W'
    if group in previous:
        rr=previous[group]
        assert r.keys()==rr.keys()
        assert all(r[k]['clip']==rr[k]['clip'] and r[k]['at']==rr[k]['at'] and r[k]['usage']['prompt_tokens']==rr[k]['usage']['prompt_tokens'] for k in r)
        print('Same answer hashes vs first',sum(r[k]['answer']==rr[k]['answer'] for k in r),'of',len(r))
    else:previous[group]=r
    for k,row in res.items():
        batch=[v for key,v in r.items() if key[:2]==k]
        row['gaps']=sum(b-a>500 for x in batch for a,b in zip(x['ts'],x['ts'][1:]))
        row['chunks']=sum(len(x['ts']) for x in batch)
        row['same_hash']=sum(r[key]['answer']==previous[group][key]['answer'] for key in r if key[:2]==k)
        csv_rows.append(row)
    print('input',min(v['usage']['prompt_tokens'] for v in r.values()),max(v['usage']['prompt_tokens'] for v in r.values()),'output',min(v['usage']['completion_tokens'] for v in r.values()),max(v['usage']['completion_tokens'] for v in r.values()),'length',sum(v['stop']=='length' for v in r.values()),'distinct',len({v['clip'] for v in r.values()}))
    print('over500',sum(x['gap500'] for x in res.values()),'events',sum(x['gaps'] for x in res.values()),'total wall',round(sum(x['wall'] for x in res.values()),2))
    print('cap,peak,kind,n,req/s,tok/s,TTFT ms,completion ms,arrival end ms,worst gap p95 and max ms,affected')
    for (k,c),row in res.items():
        print(c,row['peak'],k,row['ok'],round(row['rps'],3),round(row['tps'],1),*[round(row[x]) for x in ['ttft','end','arrival_end','gap95','gapmax','gap500']])
    metrics[tag]=res
with open('metrics.csv','w') as f:
    w=csv.DictWriter(f,fieldnames=list(csv_rows[0]),lineterminator='\n')
    w.writeheader()
    for row in csv_rows:w.writerow({k:round(v,9) if isinstance(v,float) else v for k,v in row.items()})
for i,a in enumerate(metrics):
    for b in list(metrics)[i+1:]:
        if ('P' in a)!=('P' in b):continue
        print(a,b,'changes in req/s, tok/s, TTFT, completion, arrival to completion, affected count')
        for k,x in metrics[a].items():
            y=metrics[b][k]
            print(k,*[f'{100*(y[t]/x[t]-1):+.1f}%' for t in ('rps','tps','ttft','end','arrival_end')],x['gap500'],y['gap500'])

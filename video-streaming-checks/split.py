"""Break down response times within a mixed group. Do not assign group throughput to either cohort."""
from pathlib import Path
import sys,statistics as st,math,csv,json
sizes={p[1]:int(p[2]) for x in Path('pixels.log').read_text().splitlines() if (p:=x.split())[0]=='MATCH'}
w=csv.writer(sys.stdout,lineterminator='\n')
w.writerow(('arm','workload','cap','size','n','first_ms','end_ms','arrival_end_ms','mean_tokens','affected_gt250','affected_gt500','events_gt500','max_gap_p95','max_gap_max'))
for tag in sys.argv[1:]:
    rows=[json.loads(l) for l in Path(tag+'.jsonl').read_text().splitlines()]
    rows=[x for x in rows if x.get('kind') in ('large','small','mix') and not x['error']]
    def key(x):
        return x['kind'],x['c'],'large' if sizes[x['clip']]>=32*2**20 else 'small'
    for k in sorted(set(map(key,rows))):
        batch=[x for x in rows if key(x)==k]
        gaps=[[b-a for a,b in zip(x['ts'],x['ts'][1:])] for x in batch]
        maxima=sorted(max(z,default=0) for z in gaps)
        def mean(fn):return round(st.mean(fn(x) for x in batch),1)
        w.writerow((tag,*k,len(batch),mean(lambda x:x['ts'][0]),mean(lambda x:1000*x['elapsed']),
                    mean(lambda x:1000*(x['start']-x['at']+x['elapsed'])),mean(lambda x:x['usage']['completion_tokens']),
                    sum(g>250 for g in maxima),sum(g>500 for g in maxima),sum(g>500 for z in gaps for g in z),
                    round(maxima[math.ceil(0.95*len(batch))-1],1),round(maxima[-1],1)))

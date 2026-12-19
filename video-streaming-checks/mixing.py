"""Match long decode/prefill batches with encoder event durations using enclosing host times."""
import json,sys,csv,bisect
from pathlib import Path
rows=csv.writer(sys.stdout,lineterminator='\n')
rows.writerow(['arm','group','cap','start_ms','batch','has_encoder_event','encoder_ms','nearest_gap_ms'])
for tag in sys.argv[1:]:
    events=[l.split() for l in Path(tag+'.trace').read_text().splitlines()]
    req=[json.loads(l) for l in Path(tag+'.jsonl').read_text().splitlines()]
    req=[r for r in req if r.get('kind') in ('large','small','mix') and not r['error']]
    starts=sorted(set((v['epoch']*1000,v['kind'],v['c']) for v in req))
    times=[r[0] for r in starts]
    gaps=[]
    for v in req:
        t=(v['epoch']+v['start'])*1000
        gaps.extend((t+a,b-a) for a,b in zip(v['ts'],v['ts'][1:]) if b-a>75)
    enc=[(float(r[1]),float(r[-1])) for r in events if r[0]=='encoder_gpu_elapsed']
    for k,x,y,p,thread,*args in events:
        if k!='execute_model':continue
        work=json.loads(args[0])
        if 1 not in work or max(work)<5000:continue
        x,y=float(x),float(y)
        if x<times[0]:continue
        start,kind,c=starts[bisect.bisect_right(times,x)-1]
        ms=[v for t,v in enc if x<=t<=y]
        near=max((dur for t,dur in gaps if -5<=t-x<=400),default=0)
        rows.writerow([tag,kind,c,round(x-times[0],2),args[0],int(bool(ms)),round(sum(ms),2),round(near,2)])

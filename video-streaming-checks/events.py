"""Describe the severity and distribution of SSE gaps. Never sum overlaps as wall time."""
import sys,json,statistics,csv,math
from pathlib import Path
w=csv.writer(sys.stdout,lineterminator='\n')
w.writerow('arm,kind,requests,affected_gt500,events_gt500,events_gt750,events_gt1000,gaps_per_1000_deltas,max_gap_ms,mean_per_request_worst_ms,mean_per_request_excess_ms'.split(','))
for t in sys.argv[1:]:
    rs=[json.loads(l) for l in Path(t+'.jsonl').read_text().splitlines()]
    for group in ['large','mix','small']:
        items=[r for r in rs if r.get('kind')==group and not r['error']]
        if not items:continue
        ms=[[b-a for a,b in zip(r['ts'],r['ts'][1:])] for r in items]
        flat=[v for row in ms for v in row]
        worst=[max(row,default=0) for row in ms]
        over=sum(x>500 for x in flat)
        w.writerow([t,group,len(items),sum(x>500 for x in worst),over,sum(x>750 for x in flat),sum(x>1000 for x in flat),
                    round(over*1000/len(flat),2),round(max(flat),1),round(statistics.mean(worst),1),
                    round(sum(max(0,x-500) for x in flat)/len(items),1)])

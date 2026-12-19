import csv
from collections import defaultdict
rows=defaultdict(dict)
for x in csv.DictReader(open('metrics.csv')):
    rows[x['tag']][x['kind']+x['cap']]=x
print('# Streaming measurements\n\nLatency starts at HTTP dispatch, after the client semaphore. Arrival to end includes the queue. Gap P95 is across the longest intervals between nonempty text events per request. Counts refer to affected requests. All latency columns are ms. Read the data by matched workload, with one launch per arm.\n')
for group,title in [('P','Diagnostic replays with profiling'),('W','Fresh services with no profiling hooks')]:
    tags=[t for t in rows if t.endswith(group)]
    if not tags:continue
    print("## "+title+"\n")
    print('| Workload | Arm | N | Peak | Req/s | Δ vs first | Tok/s | First text | P95 first | End | P95 end | Arrival to end | Gap P95 | Max | >500 ms |')
    print('|'+'---|'*2+'---:|'*13)
    for k,ref in rows[tags[0]].items():
        for t in tags:
            r=rows[t][k]; change=100*(float(r['rps'])/float(ref['rps'])-1)
            vals=[k,t,r['n'],r['peak'],f"{float(r['rps']):.3f}",f'{change:+.1f}%',f"{float(r['tps']):.1f}"]+[str(round(float(r[j]))) for j in ('ttft','ttft95','end','end95','arrival_end','gap95','gapmax','gap500')]
            print('| '+' | '.join(vals)+' |')
    if group=="P":print()

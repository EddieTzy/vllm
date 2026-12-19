import csv,json
from pathlib import Path
rows=list(csv.DictReader(open('metrics.csv')))
data={(v['tag'],v['kind'],int(v['cap'])):v for v in rows}
def pair(a,b):
    print('| Workload | Cap | N | Peak | Mean active | Req/s | Change | Output tok/s | Mean TTFT | P95 TTFT | Mean completion | P95 completion | Mean client queue | Mean arrival to end | P95 worst gap | >500 ms |')
    print('|---|'+'---:|'*15)
    for kind in ['mix','small','large']:
        for c in [1,4,8,16]:
            if (a,kind,c) not in data or (b,kind,c) not in data:continue
            v,w=data[a,kind,c],data[b,kind,c]
            def both(k,n=0):
                return ' → '.join(f'{float(r[k]):.{n}f}' for r in (v,w))
            delta=(float(w['rps'])/float(v['rps'])-1)*100
            print('| '+' | '.join([kind,str(c),v['n'],both('peak'),both('active',1),both('rps',3),f'{delta:+.1f}%',both('tps',1)]+[both(k) for k in ['ttft','ttft95','end','end95','queue','arrival_end','gap95','gap500']])+' |')
    if b!="BXT":print()
print('# Paired HTTP results\n\nAll times in milliseconds. Each cell compares the first arm with the second. N is per arm. Mean active measures elapsed HTTP time summed over all requests divided by group wall time. Client queue starts at the simulated arrival and ends when a request gets a concurrency slot. TTFT and completion start after that queue. Arrival to end includes it. Worst gap measures the longest pause between nonempty response chunks per request. The last column counts requests with such a gap over 500 ms.\n')
for x,y,title in [('AD','BD','Default scheduler, stock → B'),('AT','BT','1024 long-prefill cap, stock → B'),('BD','BT','Same B build, default → 1024'),('AX','BX','Supplemental C16 burst on defaults, stock → B'),('AXT','BXT','Supplemental C16 burst with 1024 cap, stock → B'),('BX','BXT','Supplemental C16 burst, B default → B at 1024')]:
    print('##',title+'\n');pair(x,y)

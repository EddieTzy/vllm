from statistics import mean,median
from collections import defaultdict
from pathlib import Path
import math
def scan(file):
    stats=defaultdict(list)
    hashes={}
    wall={}
    for line in Path(file+'.log').read_text().splitlines():
        row=line.split()
        if row[0]=='GROUP':
            wall[int(row[1])]=float(row[3]);continue
        if len(row)!=10:continue # interleaved stdout from two threads in ipc.py
        _,j,m,f,n,t,u,v,w,h=row
        if m=='W':continue
        assert hashes.setdefault(f,h)==h
        t,u,v,w=map(float,(t,u,v,w))
        stats[int(j)].append((m,f,int(n),u-t,v-u,w-v,w-t))
    print(file,'distinct matching files',len(hashes))
    for j,rows in stats.items():
        if file=='mix':assert len(rows)==46
        latency=sorted(r[-1] for r in rows)
        d=next(r for r in rows if r[1]=='draw.mp4')
        print(j,d[0],len(rows),'wall',round(wall.get(j,0),3),'mean/P95',round(mean(latency),1),round(latency[math.ceil(.95*len(rows))-1],1),'draw dispatch/decode/return/total',*[round(x) for x in d[3:]],'max small dispatch/return',*[round(max(r[i] for r in rows if r[2]<32*1024**2)) for i in (3,5)])
    if file=='mix':
        for m in 'AMZ':
            rows=[r for rs in stats.values() for r in rs if r[0]==m]
            big=[r for r in rows if r[2]>=32*1024**2]
            print(m,'big',len(big),'wall',round(sum(wall[k] for k,rs in stats.items() if rs[0][0]==m),3),'mean latency',round(mean(r[-1] for r in rows),2),'big mean return',round(mean(r[5] for r in big),2))
for file in ('replay','ipc','mix'):scan(file)

import collections,statistics
from pathlib import Path
data=collections.defaultdict(lambda:collections.defaultdict(list))
for run in ('.','independent'):
    for arm in 'AB':
        for r in Path(run,'result'+arm+'.log').read_text().splitlines():
            if not r.startswith('GROUP '):continue
            _,label,c,n,t=r.split()
            if label=='warm':continue
            data[label[:3],c][arm].append((int(n),float(t)))
for k,g in data.items():
    print(k,end=' ')
    speeds=[]
    for m in ('A','B'):
        z=g[m]
        s=sum(n for n,t in z)/sum(t for n,t in z)
        speeds.append(s)
        print(m,round(s,3),end=' ')
    print('change %',round((speeds[1]/speeds[0]-1)*100,2),'per matched group',[round((a[1]/b[1]-1)*100,2) for a,b in zip(g['A'],g['B'],strict=True)])

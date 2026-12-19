import json,statistics as s,random,math
from collections import defaultdict
from pathlib import Path
cases={}
for log in ['check.log','edge.log']:
    print(log)
    txt=Path(log).read_text()
    assert 'BUDGET OK' in txt and 'MISMATCH' not in txt
    rows=[json.loads(l[4:]) for l in txt.splitlines() if l.startswith('ROW')]
    for f in [True,False]:
        z=[r for r in rows if r['fast']==f]
        if not z:continue
        diff=[(1-s.mean(r['B'])/s.mean(r['A']))*100 for r in z]
        print('fast',f,'n',len(z),'faster',sum(x>0 for x in diff),'median pct',round(s.median(diff),2))
    for r in rows:cases[r['file']]=r['fast']
req=defaultdict(dict)
groups=defaultdict(dict)
for l in Path('http.log').read_text().splitlines():
    if l.startswith('REQ '):
        _,tag,c,f,t,d,p,o,h=l.split()
        if tag[1]!='w':req[c,tag[0]][f]=(float(t),float(d),int(p),int(o),h)
    if l.startswith('GROUP '):
        _,tag,c,n,t=l.split()
        if tag[1]!='w':groups[c][tag]=(int(n),float(t))
for c,g in groups.items():
    if len(g)!=4: continue
    a,b=req[c,'A'],req[c,'B']
    assert a.keys()==b.keys() and len(a)==46
    print('C'+c,'identical answers',sum(a[i][4]==b[i][4] for i in a),'prompt length matches',sum(a[i][2]==b[i][2] for i in a),'output tokens',sum(x[3] for x in a.values()),sum(x[3] for x in b.values()))
    for tags in [('A0','B1'),('A3','B2'),('A','B')]:
        r=[sum(n for k,(n,t) in g.items() if k.startswith(tag))/sum(t for k,(n,t) in g.items() if k.startswith(tag)) for tag in tags]
        print(tags,'req/s',*[round(x,3) for x in r],round((r[1]/r[0]-1)*100,2))
    for sub in ['all','mp4','fallback']:
        fs=sorted(i for i in a if sub=='all' or cases[i]==(sub=='mp4'))
        def pct(x,y):return round(100*(1-y/x),2)
        print(sub,len(fs))
        for idx in [0,1]:
            x=[a[i][idx] for i in fs];y=[b[i][idx] for i in fs]
            print(['TTFT','full'][idx],*[round(s.mean(v),2) for v in (x,y)],pct(s.mean(x),s.mean(y)),'median',s.median(x),s.median(y),'p95',*[sorted(v)[math.ceil(.95*len(v))-1] for v in (x,y)],'wins',sum(p>q for p,q in zip(x,y)))

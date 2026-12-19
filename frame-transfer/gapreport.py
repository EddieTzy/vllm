from pathlib import Path
import json,math,statistics as st
for arm in ['A6','B6']:
    gaps=[];rows=[];wall=0
    for l in Path('result'+arm+'.log').read_text().splitlines():
        s=l.split()
        if s[1]=='warm':continue
        if s[0]=='GROUP':
            wall+=float(s[4]);continue
        assert s[0]=='REQ'
        times=json.loads(s[10]);ds=[b-a for a,b in zip(times,times[1:])]
        gaps+=ds
        rows.append((max(ds,default=0),s[3],s[1],float(s[4]),float(s[5]),int(s[7]),float(s[9]),int(s[6]),times))
    assert len(rows)==184
    print(arm,'req/s',round(len(rows)/wall,3),'outputs',sum(r[5] for r in rows))
    for name,x in [('all gaps',gaps),('worst per request',[r[0] for r in rows]),('first',[r[3] for r in rows]),('end',[r[4] for r in rows])]:
        print(name,'n',len(x),'mean p50 p95 p99 max',*[round(y,2) for y in [st.mean(x)]+[sorted(x)[math.ceil(p*len(x))-1] for p in (.5,.95,.99,1)]],'>250/500/700/1000ms',*[sum(y>n for y in x) for n in (250,500,700,1000)])
    for g,f,label,tt,end,n,start,p,ts in sorted(rows,reverse=True):
        if g<=500:break
        a,b=max(zip(ts,ts[1:]),key=lambda t:t[1]-t[0])
        near=[k for _,k,l,t,_,_,st0,inp,_ in rows if l==label and k!=f and inp>=8000 and start+a<=st0+t<=start+b+100]
        print(f,label,round(g),near)

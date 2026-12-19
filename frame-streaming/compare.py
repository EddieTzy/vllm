from pathlib import Path
import json,statistics as st,math
def read(tag):
    x={};wall=0
    for line in Path('result'+tag+'.log').read_text().splitlines():
        s=line.split()
        if s[1]=='warm':continue
        if s[0]=='GROUP':
            wall+=float(s[-1]);continue
        ts=json.loads(s[10])
        assert s[0]=='REQ' and len(ts)>0 and float(s[5])>=ts[-1]-.01
        x[s[1],s[3]]=[float(s[4]),float(s[5]),max((b-a for a,b in zip(ts,ts[1:])),default=0),int(s[6]),int(s[7]),s[8]]
    assert len(x)==184
    return x,wall
def compare(a,b):
    x={};y={};t=u=0
    for i,j in zip(a.split(','),b.split(',')):
        r,w=read(i);s,z=read(j);assert r.keys()==s.keys() and not r.keys()&x.keys()
        x.update(r);y.update(s);t+=w;u+=z
    print(a,'vs',b,len(x),'hash matches',sum(x[k][-1]==y[k][-1] for k in x))
    assert all(x[k][3]==y[k][3] for k in x)
    for data,w in [(x,t),(y,u)]:
        print('req/s',round(len(data)/w,3),'tok/s',round(sum(v[4] for v in data.values())/w,2))
        for n,i in enumerate(['first','end','worst gap']):
            v=sorted(v[n] for v in data.values())
            print(i,'mean p95 max',*[round(k,2) for k in [st.mean(v),v[math.ceil(.95*len(v))-1],max(v)]],'>250/500ms',sum(k>250 for k in v),sum(k>500 for k in v))
    print('throughput %',round((t/u-1)*100,2))
for a,b in [('A6','B6'),('B6','B10'),('A10','B10'),('BH','B11'),('A11','B11'),('A10,A11','B10,B11'),('B6,BH','B10,B11')]:compare(a,b)

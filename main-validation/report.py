import math,statistics,collections
from pathlib import Path

def parse(arm):
    times=collections.defaultdict(float)
    requests=collections.defaultdict(dict)
    for line in Path('result'+arm+'.log').read_text().splitlines():
        kind,label,c,*vals=line.split()
        if label=='warm':continue
        key=label[:3]+"/C"+c
        if kind=="GROUP":
            times[key]+=float(vals[1])
        else:
            assert kind=='REQ'
            file,first,full,n_in,n_out,h=vals
            requests[key][label,file]=[float(first),float(full),int(n_in),int(n_out),h]
    return times,requests
ta,a=parse('A')
tb,b=parse('B')
assert a.keys()==b.keys()
for key in a:
    x,y=a[key],b[key]
    assert x.keys()==y.keys()
    n=len(x)
    print(key,'pairs',n,'prompt tokens equal',sum(x[i][2]==y[i][2] for i in x),'answers equal',sum(x[i][-1]==y[i][-1] for i in x))
    def compare(tag,u,v):print(tag,round(u,3),round(v,3),round((v/u-1)*100,2))
    compare('req/s',n/ta[key],n/tb[key])
    na,nb=[sum(r[3] for r in d.values()) for d in [x,y]]
    compare('output tokens',na,nb)
    compare('tok/s',na/ta[key],nb/tb[key])
    for j,field in enumerate(['first','full']):
        u,v=[sorted(r[j] for r in d.values()) for d in [x,y]]
        compare('mean '+field,statistics.mean(u),statistics.mean(v))
        compare('median '+field,statistics.median(u),statistics.median(v))
        p=math.ceil(.95*n)-1
        compare('p95 '+field,u[p],v[p])
    for ext in ['mp4','other']:
        rows=[i for i in x if i[1].endswith('.mp4')==(ext=='mp4')]
        if rows:compare(ext+' first',*[statistics.mean(d[i][0] for i in rows) for d in [x,y]])

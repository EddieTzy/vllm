import sys,statistics as st,math
from pathlib import Path
def read(arm):
    rows={};seconds={}
    for l in Path('result'+('B5' if arm=='B3' else arm)+'.log').read_text().splitlines():
        x=l.split()
        if len(x)<2 or x[1]=='warm':continue
        if x[0]=='REQ':
            k=(int(x[2]),x[1],x[3])
            assert k not in rows
            rows[k]=(float(x[4]),float(x[5]),int(x[6]),int(x[7]),x[8])
        if x[0]=='GROUP':
            seconds[(int(x[2]),x[1])]=float(x[4])
    assert len(rows)==230 and len(seconds)==5
    return rows,seconds
def metrics(r,secs):
    def p95(xs):return sorted(xs)[math.ceil(.95*len(xs))-1]
    first,lat,inp,out,_=zip(*r)
    return len(r)/secs,st.mean(first),p95(first),st.mean(lat),p95(lat),sum(out)/secs
for js in [[j] for j in sys.argv[1:]]+([sys.argv[1:]] if len(sys.argv)>2 else []):
    print('runs',js,'req/s, mean/P95 first text ms, mean/P95 completion ms, output tok/s')
    for c in [1,4]:
        sides=[];pairs=[]
        for arm in 'AB':
            rr=[];secs=0;keys=[]
            for j in js:
                r,s=read(arm+j)
                for k in sorted(r):
                    if k[0]==c:
                        rr.append(r[k]);keys.append(k)
                secs+=sum(v for k,v in s.items() if k[0]==c)
            sides.append(metrics(rr,secs));pairs.append((keys,rr))
        assert pairs[0][0]==pairs[1][0]
        print('C',c,'n',len(rr),'same input length/output hash',*[sum(a[i]==b[i] for a,b in zip(pairs[0][1],pairs[1][1])) for i in (2,4)])
        for a,x in zip('AB',sides):print(a,*[round(v,3) for v in x])
        print('%',*[round((y/x-1)*100,2) for x,y in zip(*sides)])
        for name in ['draw.mp4','pedestrians.avi','Big_Buck_Bunny_720_10s_10MB.mp4','other']:
            def sub(k):return k[2]==name if name!='other' else k[2] not in ['draw.mp4','pedestrians.avi','Big_Buck_Bunny_720_10s_10MB.mp4']
            print(name,'mean TTFT',*[round(st.mean(row[0] for k,row in zip(keys,rows) if sub(k)),1) for keys,rows in pairs])

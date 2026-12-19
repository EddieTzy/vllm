import sys,json,statistics as st,math
from pathlib import Path
def read(tag,c):
    r={};w={}
    for l in Path('result'+tag+'.log').read_text().splitlines():
        s=l.split()
        if s[0] not in ['REQ','GROUP'] or s[1]=='warm' or int(s[2])!=c:continue
        if s[0]=='GROUP':
            w[s[1]]=float(s[4]);continue
        ts=json.loads(s[10])
        assert ts and s[0]=='REQ'
        k=(s[1],s[3]);assert k not in r
        r[k]=(float(s[4]),float(s[5]),max([b-a for a,b in zip(ts,ts[1:])] or [0]),int(s[6]),int(s[7]),s[8])
    assert len(r)==46*len(w) and len(w)==(1 if c==1 else 8)
    return r,w
def p95(a):return sorted(a)[math.ceil(.95*len(a))-1]
big={'draw.mp4','pedestrians.avi','Big_Buck_Bunny_720_10s_10MB.mp4'}
def main(tags):
    for c in [1,4]:
        print('C',c)
        variants={tag:read(tag,c) for tag in tags}
        for tag,(r,w) in variants.items():
            print(tag,len(r),'req/s, tok/s',round(len(r)/sum(w.values()),4),round(sum(a[4] for a in r.values())/sum(w.values()),3))
            for i,metric in enumerate(['first','completion','worst gap']):
                vals=[a[i] for a in r.values()]
                print(metric,'mean p95 max',*[round(z,2) for z in (st.mean(vals),p95(vals),max(vals))],'>250,500',*[sum(v>t for v in vals) for t in [250,500]])
            for f in sorted(big)+['other']:
                vals=[a[0] for k,a in r.items() if (k[1]==f if f!='other' else k[1] not in big)]
                print(f,'mean first',round(st.mean(vals),2))
        for x,y in [('A','B'),('B','C'),('A','C')]:
            if x not in variants or y not in variants:continue
            a,t=variants[x];b,u=variants[y]
            assert a.keys()==b.keys() and all(a[k][3]==b[k][3] for k in a)
            print(x,'->',y,'throughput %',round((sum(t.values())/sum(u.values())-1)*100,2),'per group',*[round((t[k]/u[k]-1)*100,2) for k in t])
            print('same text',sum(a[k][5]==b[k][5] for k in a),'of',len(a),'first and completion %',*[round((sum(z[i] for z in b.values())/sum(z[i] for z in a.values())-1)*100,2) for i in [0,1]])
if __name__=='__main__':main(sys.argv[1:] or ['A','B','C'])

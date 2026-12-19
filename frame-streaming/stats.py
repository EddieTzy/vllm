import sys,json,math,statistics as st
from pathlib import Path
def quant(x,p):return sorted(x)[math.ceil(len(x)*p)-1]
def detail(tag):
    rows=[];wall=0;group=[]
    for l in Path('result'+tag+'.log').read_text().splitlines():
        s=l.split()
        if s[1]=='warm':continue
        if s[0]=='GROUP':
            wall+=float(s[4]);group.append(46/float(s[4]));continue
        ts=json.loads(s[10]);ds=[b-a for a,b in zip(ts,ts[1:])]
        rows.append([float(s[4]),float(s[5]),max(ds,default=0),int(s[7])])
    assert len(rows)==184
    print(tag,'req/s',round(184/wall,3),'tok/s',round(sum(r[3] for r in rows)/wall,2),'groups',*[round(g,3) for g in group])
    for i,name in enumerate(['first','end','max_gap']):
        x=[r[i] for r in rows]
        print(name,'avg p50 p95 p99 max',*[round(a,1) for a in (st.mean(x),quant(x,.5),quant(x,.95),quant(x,.99),max(x))],'>250/500',sum(a>250 for a in x),sum(a>500 for a in x))
if __name__=='__main__':
    for tag in sys.argv[1:]:detail(tag)

import json,sys,gzip
from pathlib import Path
for tag in sys.argv[1:]:
    events=[]
    def add(track,name,t,u,attrs):
        events.append(dict(ph='X',name=name,pid=1,tid=track,ts=round(t*1000),dur=max(1,round((u-t)*1000)),args=attrs))
    begin=1e20
    for l in Path('result'+tag+'.log').read_text().splitlines():
        s=l.split()
        if s[0]!='REQ' or s[1]=='warm':continue
        start=float(s[9]);ts=[start+i for i in json.loads(s[10])]
        begin=min(begin,start)
        for a,b in zip(ts,ts[1:]):
            if b-a>100:
                add('client gaps '+s[3],s[3],a,b,{'group':s[1],'ms':round(b-a,2)})
        if int(s[6])>8000:
            add('large request '+s[3],s[3],start,ts[0],{'prompt tokens':int(s[6])})
    for l in Path(tag+'.trace').read_text().splitlines():
        name,t,u,p,tid,*rest=l.split()
        if float(u)<begin:continue
        if name=='encoder_gpu_elapsed':continue # query time isn't a GPU end timestamp
        add(name+' '+tid,name+' '+''.join(rest),float(t),float(u),dict(pid=p))
    with gzip.open(tag+'.json.gz','wt') as f:json.dump({'traceEvents':events},f)

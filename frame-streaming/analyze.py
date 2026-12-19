import sys,json,collections,statistics as st
from pathlib import Path
for tag in sys.argv[1:]:
    rows=[]
    for l in Path('result'+tag+'.log').read_text().splitlines():
        s=l.split()
        if s[0]!='REQ' or s[1]=='warm':continue
        start=float(s[9]);ts=[start+i for i in json.loads(s[10])]
        rows.append((s[1],s[3],ts,int(s[6])))
    base=min(r[2][0] for r in rows)
    events=collections.defaultdict(list)
    for l in Path(tag+'.trace').read_text().splitlines():
        if len(l.split())<5:continue
        k,a,b,pid,tid,*rest=l.split()
        if float(b)>=base:events[k].append((float(a),float(b),' '.join(rest)))
    print(tag,len(rows))
    for name,ev in events.items():
        d=[b-a if name!='encoder_gpu_elapsed' else float(r) for a,b,r in ev]
        print(name,len(d),'mean/max ms',round(st.mean(d),2),round(max(d),2))
    gaps=sorted((b-a,a,b,g,f) for g,f,ts,n in rows for a,b in zip(ts,ts[1:]))
    print('worst',round(gaps[-1][0]),'>250/500',*[sum(g[0]>i for g in gaps) for i in (250,500)])
    seen=[]
    for gap,t,u,label,f in gaps[::-1]:
        if any(abs(t-x)<30 for x in seen):continue
        seen.append(t)
        if len(seen)>7:break
        print(label,f,'gap',round(gap),'large TTFT',[(k,round(ts[0]-t)) for g,k,ts,n in rows if g==label and n>8000 and t-1000<ts[0]<u+1800])
        for k,ev in events.items():
            e=[(round(a-t),round(b-t),v) for a,b,v in ev if b>=t and a<=u and (b-a>40 or (k=='execute_model' and len(v)>10) or k=='encoder_gpu_elapsed')]
            if e:print(' ',k,e[:5])

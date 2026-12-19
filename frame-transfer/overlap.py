from pathlib import Path
for arm in ('A3','B5','A4','B4'):
    r=[]
    for l in Path('result'+arm+'.log').read_text().splitlines():
        s=l.split()
        if s[0]!='REQ' or s[1]=='warm' or s[2]!='4':continue
        start=float(s[9]);first=start+float(s[4]);end=start+float(s[5])
        r.append((s[1],s[3],first,end,int(s[6]),int(s[7])))
    slow=[x for x in r if x[3]-x[2]>700]
    hits=0
    for label,name,t,e,n,out in slow:
        overlap=[f for l,f,y,z,a,b in r if label==l and f!=name and t<y<=e and a>=8000]
        hits+=bool(overlap)
        print(label,name,round(e-t),out,overlap)
    print(arm,'post-first >700ms',len(slow),'other large prompt first text within interval',hits)

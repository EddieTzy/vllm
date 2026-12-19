from pathlib import Path
import statistics as s,math,json,sys
mp4="--mp4" in sys.argv
fast={json.loads(l[4:])['file'] for l in Path('check.log').read_text().splitlines() if l.startswith('ROW ') and json.loads(l[4:])['fast']}
for c in ['1','4']:
 d={'A':{},'B':{}}
 time={'A':0,'B':0}
 for file in (['mp210.log','mp211.log'] if mp4 else ['http.log','r124.log','r125.log','r126.log']):
    g={'A':0,'B':0}
    for l in Path(file).read_text().splitlines():
        x=l.split()
        if not x or x[0] not in ('REQ','GROUP') or x[2]!=c or x[1][1]=='w':continue
        m=x[1][0]
        if x[0]=='GROUP':
            time[m]+=float(x[4]);g[m]+=float(x[4])
        else:
            d[m][file,x[3]]=(float(x[4]),float(x[5]),int(x[6]),int(x[7]),x[8])
    if g['A']:print(c,file,'rate gain',round((g['A']/g['B']-1)*100,2))
 a,b=d.values()
 assert a.keys()==b.keys() and len(a)==(48 if mp4 else 46 if c=='1' else 184)
 print(c,'answers equal',sum(a[i][4]==b[i][4] for i in a),'prompt length equal',sum(a[i][2]==b[i][2] for i in a),'pairs',len(a))
 def p(name,x,y):print(name,round(x,3),round(y,3),round(100*(y/x-1),2))
 p('req/s',len(a)/time['A'],len(b)/time['B'])
 p('output tokens',sum(r[3] for r in a.values()),sum(r[3] for r in b.values()))
 p('tok/s',sum(r[3] for r in a.values())/time['A'],sum(r[3] for r in b.values())/time['B'])
 for subset in ['ALL','MP4','OTHER']:
    keys=[i for i in a if subset=='ALL' or (i[1] in fast)==(subset=='MP4')]
    if not keys:continue
    print(subset,len(keys))
    for col,name in enumerate(['first','full']):
        x,y=[sorted(r[k][col] for k in keys) for r in (a,b)]
        p('mean '+name,s.mean(x),s.mean(y))
        p('median '+name,s.median(x),s.median(y))
        pos=math.ceil(.95*len(x))-1
        p('p95 '+name,x[pos],y[pos])

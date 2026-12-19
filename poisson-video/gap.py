import json,sys
for tag in sys.argv[1:]:
    rs=[json.loads(x) for x in open(tag+'.jsonl')]
    rs=[r for r in rs if r.get('kind') in ('mix','small','large') and not r['error']]
    stalls=[]
    for r in rs:
        g=max(((b-a,a,b) for a,b in zip(r['ts'],r['ts'][1:])),default=(0,0,0))
        if g[0]<=500:continue
        overlap=[s['clip'] for s in rs if s['kind']==r['kind'] and s['c']==r['c'] and s!=r and s['usage']['prompt_tokens']>=8000 and g[1]-50<1000*(s['start']-r['start'])+s['ts'][0]<g[2]+500]
        stalls.append((round(g[0],2),r['kind'],r['c'],r['clip'],overlap))
    print(tag,len(stalls),'/',len(rs),'stop=length',sum(r['stop']=='length' for r in rs),'max',max(stalls,default=None))
    for stall in stalls:print(*stall)

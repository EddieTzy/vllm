from pathlib import Path
import json,sys,statistics as st
for tag in sys.argv[1:]:
    p=json.load(open('burst.json' if 'X' in tag else 'plan.json'))
    lookup={(g['kind'],g['c'],i):x for g in p for i,x in enumerate(g['requests'])}
    lines=[json.loads(l) for l in open(tag+'.jsonl')]
    groups=[l for l in lines if 'group' in l]
    assert len(groups)==len(p)
    normal=[];over=[]
    for r in lines:
        if 'group' in r:continue
        key=(r['kind'],r['c'],r['i']);s=lookup.pop(key)
        assert r['clip']==s['clip'] and r['at']==s['at']
        if key[0]=='over':
            assert '715827880' in r['error'] and '400' in r['error'];over.append(r)
        else:
            assert not r['error'] and r['ts'] and r['usage']['completion_tokens']<=s['limit']
            if key[0]!='warm':normal.append(r)
    assert not lookup
    print(tag,len(normal),'OK',len(over),'over-budget 400','length stops',sum(x['stop']=='length' for x in normal),'total input/output',sum(x['usage']['prompt_tokens'] for x in normal),sum(x['usage']['completion_tokens'] for x in normal),'worst schedule drift ms',round(1000*max(x['start']-x['queue']-x['at'] for x in normal),2))

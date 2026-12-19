import json,statistics as s
from pathlib import Path
rows=[json.loads(l[4:]) for l in (Path(__file__).resolve().parent/'pixels.log').read_text().splitlines() if l.startswith('ROW ')]
assert len(rows)==58 and 'BUDGET OK' in (Path(__file__).resolve().parent/'pixels.log').read_text()
cases={r['file']:r for r in rows}
assert len(cases)==58
for key in ['A','B']:
    seen={}
    for line in Path(f'result{key}.log').read_text().splitlines():
        if not line.startswith('REQ '):continue
        _,label,c,f,first,full,p,o,h=line.split()
        if label=='warm':continue
        seen[label,c,f]=(float(first),float(full),p,o,h)
    assert len(seen)==210
    assert len(set(f for label,c,f in seen))==46
    if key=='A':a=seen
    else:b=seen
assert a.keys()==b.keys()
print('unique videos',len(set(f for _,_,f in a)))
print('all equal prompt lengths',sum(a[i][2]==b[i][2] for i in a),len(a))
for label,c in sorted(set((l,c) for l,c,f in a)):
    ids=[i for i in a if i[:2]==(label,c)]
    print(label,c,len(ids),'identical text',sum(a[i][-1]==b[i][-1] for i in ids))
    for flag in (True,False):
        keys=[i for i in ids if cases[i[2]]['fast']==flag]
        if not keys:continue
        tt=[s.mean(r[i][0] for i in keys) for r in (a,b)]
        print('eligible',flag,len(keys),'first ms',*[round(x,2) for x in tt],'pct',round((tt[1]/tt[0]-1)*100,2),'wins',sum(a[i][0]>b[i][0] for i in keys))

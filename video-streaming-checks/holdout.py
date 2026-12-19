"""New Poisson arrivals over previous videos. Warmup excluded."""
import json,random
from pathlib import Path
rng=random.Random(728331)
prior=json.loads(Path('plan.json').read_text())
questions=sorted({r["question"] for g in prior for r in g["requests"]})
assert len(questions)==12
plan=prior[:1]
skip={r['clip'] for r in plan[0]['requests']}
small=[];large=[]
for row in Path("../poisson-video/meta.txt" if Path("../poisson-video").is_dir() else "../field/meta.txt").read_text().splitlines():
    clip,w,h,d,n,codec=row.split()
    if int(n)>715827880 or clip in skip:continue
    (large if int(n)>=32*1024**2 else small).append(clip)
def group(kind,c,files,rate):
    rows=[]
    t=0
    rng.shuffle(files)
    for i,f in enumerate(files):
        if i:t+=rng.expovariate(rate)
        rows.append(dict(clip=f,at=round(t,6),question=rng.choice(questions),limit=rng.choice([320,384,448,512])))
    plan.append(dict(kind=kind,c=c,rate=rate,requests=rows))
group('large',16,large.copy(),12)
for c,n,rate in [(4,24,5),(8,30,8),(16,42,14)]:
    group('mix',c,rng.sample(large,n//3)+rng.sample(small,2*n//3),rate)
Path('holdout.json').write_text(json.dumps(plan,ensure_ascii=False,indent=1))

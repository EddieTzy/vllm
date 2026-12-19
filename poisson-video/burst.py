from plan import *
plan.clear()
rng.seed(527813)
warm=['Moments01.mp4','Moments03.mp4','ssv202.webm','sample_demo_1.mp4']
group('warm',4,warm,12)
small=[f for f in groups['small'] if f not in warm]
large=groups['large'].copy()
rng.shuffle(small);rng.shuffle(large)
group('small',16,small,32)
group('large',16,large,12)
mix=rng.sample(small,22)+rng.sample(large,10)
rng.shuffle(mix)
group('mix',16,mix,18)
for g in plan[1:]:
    for x in g['requests']:
        x['limit']=rng.choice([384,448,512])
Path('burst.json').write_text(json.dumps(plan,ensure_ascii=False,indent=1))

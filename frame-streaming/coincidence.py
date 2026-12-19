from pathlib import Path
import sys,json
for tag in sys.argv[1:]:
    ev=[l.split() for l in Path(tag+'.trace').read_text().splitlines()]
    spans=lambda k:[(float(a),float(b),v) for name,a,b,p,tid,*v in ev if name==k]
    steps=spans('_process_engine_step')
    calls=spans('execute_model')
    videos=spans('encoder_gpu_elapsed')
    outputs=spans('process_outputs')
    for l in Path('result'+tag+'.log').read_text().splitlines():
        s=l.split()
        if s[0]!='REQ' or s[1]=='warm':continue
        start=float(s[9]);ts=[start+i for i in json.loads(s[10])]
        for t,u in zip(ts,ts[1:]):
            if u-t<=500:continue
            z=max(min(b,u)-max(a,t) for a,b,_ in steps)
            big=[(round(a-t),v[0]) for a,b,v in calls if -400<a-t<20 and max(json.loads(v[0]) or [0])>5000]
            gpu=[round(float(v[0])) for a,b,v in videos if -400<a-t<20 and float(v[0])>100]
            print(tag,s[1],s[3],round(t,2),round(u-t,1),round(z,1),big,gpu,'outputs during gap',sum(t+5<a<u-5 for a,b,v in outputs))

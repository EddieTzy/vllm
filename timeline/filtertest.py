from pathlib import Path
import ast,io,time,statistics
def load(f):
    n=next(x for x in ast.parse(Path(f).read_text()).body if isinstance(x,ast.FunctionDef) and x.name=='_has_complete_mp4_timeline')
    env={'BytesIO':io.BytesIO}
    exec(ast.unparse(n),env)
    return env[n.name]
import av
func=[load(f) for f in ['v1.py','v2.py']]
for f in [Path('/study/corrupted.mp4'),*sorted(Path('/study/media').glob('*.mp4')),*sorted(Path('/study/edges').glob('*.mp4'))]:
    data=f.read_bytes()
    with av.open(f.as_posix()) as c:n=c.streams.video[0].frames
    res=[[],[]]; good=[None,None]
    for i in [0,1,1,0]*4:
        t=time.perf_counter()
        good[i]=func[i](data,n)
        res[i].append((time.perf_counter()-t)*1000)
    print('MT',f.name,*good,*[round(statistics.median(x[2:]),3) for x in res])

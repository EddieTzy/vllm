import statistics as st
from collections import defaultdict
for fname in ['media_test.log','lazy.rows']:
 d=defaultdict(lambda:defaultdict(list))
 for line in open(fname):
    if not line.startswith('ROW'):continue
    _,file,mode,t,m,*_=line.split()
    d[file][mode].append(float(t))
    if fname=='media_test.log':d[file][mode+'meta'].append(float(m))
 for file,z in d.items():
    m={k:round(st.median(v[1:]),2) for k,v in z.items()}
    print(fname,file,m,round(100*(1-m['B']/m['A']),1))

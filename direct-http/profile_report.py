from collections import defaultdict
import statistics as st
data=defaultdict(list)
for l in open('profile.log'):
    if not l[:1].isdigit():continue
    j,m,f,t,rss=l.split()
    if int(j)>=2:data[f,m].append((float(t),float(rss)))
for f in sorted({k[0] for k in data}):
    a,b=[data[f,m] for m in 'BC']
    assert len(a)==len(b)==2
    t,u=st.mean(x[0] for x in a),st.mean(x[0] for x in b)
    print(f,'ms B C delta%',round(t,2),round(u,2),round(100*(u/t-1),2))
for m in 'BC':
    print(m,'worker max RSS MiB',max(v[1] for k in data if k[1]==m for v in data[k]))

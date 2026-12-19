import csv,hashlib,statistics
from collections import defaultdict
d=defaultdict(lambda:defaultdict(list))
with open('video.csv','w') as out:
 w=csv.writer(out,lineterminator="\n")
 w.writerow('file arm in_tokens out_tokens load_ms first_ms full_ms answer_hash'.split())
 for l in open('abvideo.log'):
    if l.startswith('FIRST '):tt=float(l.split()[1])
    if l.startswith('TIMING video'):load=float(l.split()[2])
    if not l.startswith('RESULT ') or 'warm' in l:continue
    _,mode,fn,nt,no,t,*_=l.split()
    h=hashlib.sha256(l.split(') ',1)[1].encode()).hexdigest()
    w.writerow([fn,mode,nt,no,load,tt,t,h])
    d[fn][mode[0]].append((load,tt,float(t),h))
for f,z in d.items():
 assert len(z['A'])==len(z['B'])==2
 a,b=[[statistics.mean(x) for x in list(zip(*z[m]))[:3]] for m in 'AB']
 print(f,'distinct',len(set(r[3] for v in z.values() for r in v)),[(round(x,1),round(y,1),round((1-y/x)*100,1)) for x,y in zip(a,b)])

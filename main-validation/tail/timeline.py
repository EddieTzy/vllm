from pathlib import Path
import random
for path in ["","independent/"]:
 for arm in "AB":
  for seed in (123,125):
   rows=[s.split() for s in Path(path+"result"+arm+".log").read_text().splitlines() if s.startswith(f"REQ mix{seed} 4 ")]
   seq=sorted(s[3] for s in rows)
   random.Random(seed).shuffle(seq)
   t={f:0 for f in seq[:4]}
   prev=0
   for i,s in enumerate(rows):
    f=s[3];end=t[f]+float(s[5])
    if i+4<len(seq):t[seq[i+4]]=end
    assert end>=prev-2,(f,end,prev)
    prev=end
   origin=t['draw.mp4']
   print(path,arm,seed)
   for s in rows:
    f=s[3];a=t[f]-origin;b=a+float(s[4])
    if -1<=a<3600 or float(s[4])>1000:print(f,round(a),round(b),s[4])

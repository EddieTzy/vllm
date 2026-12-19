from collections import defaultdict
import statistics as s,csv
rows=defaultdict(list)
tim={}
with open('samples.csv','w') as fo:
 w=csv.writer(fo);w.writerow('file prompt output full first load preprocess hf'.split())
 for line in open('run.log'):
    if line.startswith('TIMING'):
        _,k,t=line.split()
        tim[k]=float(t)
    if line.startswith('FIRST'):tim['first']=float(line.split()[1])
    if 'RESULT ' in line:
        a=line.split('RESULT ')[1].split()
        if a[0]=='repeat':
            row=[*map(float,a[2:5]),tim.get('first',0),tim.get('video',tim.get('image',0)),tim.get('proc',0),tim.get('hf',0)]
            rows[a[1]].append(row);w.writerow([a[1],*row])
        tim={}
for k,r in rows.items():print(k,len(r),*[round(s.median(x),2) for x in zip(*r)])

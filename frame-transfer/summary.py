import report
from statistics import mean
from math import ceil
for c in (1,4):
    for arm,runs in [('A','34'),('B','34')]:
        rows=[v for run in runs for k,v in report.read(arm+run)[0].items() if k[0]==c]
        def quant(q,x):return round(sorted(x)[ceil(len(x)*q)-1],2)
        print(c,arm,'n',len(rows),'output tokens',sum(v[3] for v in rows))
        for name,values in [('TTFT',[v[0] for v in rows]),('completion',[v[1] for v in rows]),('after first text',[v[1]-v[0] for v in rows])]:
            print(name,'mean,P50,P95,P99,max',round(mean(values),2),*[quant(q,values) for q in (.5,.95,.99,1)])
        print('completion >2s, >2.5s, >3s, >4s',[sum(v[1]>n for v in rows) for n in (2000,2500,3000,4000)])

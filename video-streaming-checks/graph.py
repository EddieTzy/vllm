from pathlib import Path
import sys,csv,re
writer=csv.writer(sys.stdout,lineterminator='\n')
writer.writerow(('arm','batch','mode','steps','tokens'))
for tag in sys.argv[1:]:
    v={}
    for l in Path(tag+'.cg').read_text().splitlines():
        if l.startswith(('vllm:cudagraph_step_tokens_sum{','vllm:cudagraph_step_tokens_count{')):
            mode=re.search('runtime_mode="([^"]+)"',l)[1]
            batch=re.search('batch="([^"]+)"',l)[1]
            stat=l.split('{')[0].split('_')[-1]
            v.setdefault((batch,mode,stat),[]).append(float(l.split()[-1]))
    for b,m in sorted({(b,m) for b,m,_ in v}):
        a,z=v[b,m,'count']
        c,d=v[b,m,'sum']
        writer.writerow((tag,b,m,int(z-a),int(d-c)))

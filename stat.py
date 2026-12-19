import sys,json,gzip,collections,bisect,re
for path in sys.argv[1:]:
 d=json.load(gzip.open(path))['traceEvents']
 spans=collections.defaultdict(list)
 for e in d:
    if e.get('cat')!='gpu_user_annotation' and e.get('ph')=='X' and e['name'] in ['VISION','STEP','VATTN','VMLP','PROCESS','aten::contiguous','aten::copy_']:spans[e['name']].append((e['ts'],e['ts']+e['dur']))
 print(path,[(k,len(v),round(sum(b-a for a,b in v)/1000,2)) for k,v in spans.items()][:10])
 def inside(k,x):return any(a<=x<b for a,b in spans[k])
 corr={e['args']['correlation']:e['ts'] for e in d if e.get('cat') in ['cuda_runtime','cuda_driver'] and 'correlation' in e.get('args',{})}
 by=collections.Counter();names=collections.Counter();cnt=collections.Counter()
 for e in d:
    if e.get('cat') not in ['kernel','gpu_memcpy','gpu_memset']:continue
    ts=corr.get(e['args'].get('correlation'),-1)
    n=e['name'];t=e['dur']/1000
    if inside('VISION',ts):
        if inside('VATTN',ts):
            k='attn'
            if inside('aten::contiguous',ts):k='contig'
            elif 'flash_fwd' in n:k='flash'
            elif re.search('rotary|rope',n,re.I):k='rope'
        elif inside('VMLP',ts):k='mlp'
        else:k='other'
        names[k,n]+=t;cnt[k,n]+=1
    elif inside('STEP',ts): k='lm'
    else:k='rest'
    by[k]+=t
 print({k:round(v,3) for k,v in by.items()})
 for (k,n),t in names.most_common(18):print(k,cnt[k,n],round(t,3),n[:110])

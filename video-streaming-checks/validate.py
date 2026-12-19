"""Verify the plan, version stamps, raw request matches and reproducible aggregates."""
from pathlib import Path
import json,hashlib,gzip,sys
def sha(f):
    return hashlib.sha256(Path(f).read_bytes()).hexdigest()
for tag in sys.argv[1:]:
    diagnostic=tag.endswith('P')
    src=Path('plan.json') if diagnostic else Path('holdout.json')
    if not src.is_file():src=Path('../poisson-video/plan.json')
    plan=json.loads(src.read_text())
    groups={(g['kind'],g['c']):g for g in plan}
    dataset=[json.loads(l) for l in Path(tag+'.jsonl').read_text().splitlines()]
    assert len(groups)==sum('group' in a for a in dataset)
    assert len(dataset)==sum(len(g['requests'])+1 for g in plan)
    seen=set()
    for r in dataset:
        if 'group' in r:
            assert r['n']==len(groups[r['group'],r['c']]['requests'])
            assert r['ok']==(0 if r['group']=='over' else r['n'])
            continue
        k=(r['kind'],r['c'],r['i'])
        assert k not in seen
        seen.add(k)
        item=groups[k[:2]]['requests'][k[2]]
        assert item['clip']==r['clip'] and item['at']==r['at']
        if k[0]=='over':
            assert r['error'] and '400' in r['error']
        else:
            assert not r['error'] and r['ts'] and r['ts']==sorted(r['ts'])
            assert 0<r['usage']['completion_tokens']<=item['limit']
    if diagnostic:
        with gzip.open(tag+'.json.gz') as stream:
            assert len(json.load(stream)['traceEvents'])>1000
    lines=Path('version'+tag).read_text().splitlines()
    assert lines[-1]=='Python 3.13.18'
    op='92c1e528' if tag.startswith('A') else '39c60180' if diagnostic else '958e2c3b'
    assert lines[0].startswith(op)
    if tag[1]=='0':assert lines[1].startswith('9a9dd328')
    else:assert lines[1].startswith(sha('schedule_'+tag[1]+'.py'))
    assert Path(tag+'.cg').read_text().count('# HELP vllm:cudagraph_step_tokens ')==2
    print(tag,'plan, schedule, decoder, counts, admission and token ceilings verified')

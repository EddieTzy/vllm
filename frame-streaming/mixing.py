import json
for tag in ('AP','BP'):
    first=min(float(s.split()[9]) for s in open('result'+tag+'.log') if s.startswith('REQ mix'))
    print(tag)
    for l in open(tag+'.trace'):
        s=l.split()
        if s[0]=='execute_model' and float(s[1])>=first and max(json.loads(s[5]) or [0])>=8000:print(s[1],s[5])

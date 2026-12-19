"""One dot per request. Duplicate or close gaps are vertically separated."""
from pathlib import Path
import json,math,sys
from xml.sax.saxutils import escape
from xml.etree.ElementTree import fromstring
ids = ['A0W','F0W','G1W','G2W','G3W','G4W']
variants=['Upstream','Shared frames','Video budget','Budget + decode step','First chunk only','First + spacing']
colors=['#5a667c','#1469be','#068568','#8554ad','#ba5719','#1c768f']
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1140" height="924" viewBox="0 0 1140 924" role="img" aria-label="Qwen3-VL throughput and maximum text gap per request"><rect width="1140" height="924" rx="14" fill="#f7f9fc"/>']
def text(x,y,body,size=14,color='#23334f',bold=0,anchor='start'):
    svg.append(f'<text x="{x}" y="{y}" fill="{color}" text-anchor="{anchor}" font-family="system-ui,sans-serif" font-size="{size}" font-weight="{700 if bold else 400}">{escape(body)}</text>')
def line(x,y,x2,y2,col,dash='none'):
    svg.append(f'<line x1="{x}" y1="{y}" x2="{x2}" y2="{y2}" stroke="{col}" stroke-dasharray="{dash}"/>')
text(34,42,'Qwen3-VL  ·  Throughput and the longest pause in each response',24,bold=1)
text(34,69,'RTX PRO 6000   /   121 requests per run   /   Nonempty HTTP text deltas   /   One launch per variant',14)
text(34,92,'Rows 1–2 use upstream scheduling. Rows 3–6 are separate scheduling experiments with shared frames.',14)
allrows={tag:[json.loads(s) for s in Path(tag+'.jsonl').read_text().splitlines()] for tag in ids}
for k,kind in enumerate(['large','mix']):
    y=116+372*k
    n=25 if kind=='large' else 96
    label='First use  ·  C16  ·  25 distinct large videos' if kind=='large' else 'Mixed  ·  C4, C8 and C16  ·  96 requests, one-third large by count'
    svg.append(f'<rect x="22" y="{y}" width="1096" height="357" rx="10" fill="white"/>')
    text(38,y+29,label,18,bold=1)
    for x,title in [(39,'Variant'),(267,'Req/s'),(366,'First text'),(474,'>500 ms')]:
        text(x,y+54,title,13,bold=1,anchor='start' if x<100 else 'end')
    text(511,y+54,'Maximum gap per request (ms)',13,bold=1)
    scale=600/(1500 if kind=='large' else 1000)
    for x in range(0,(1500 if kind=='large' else 1000)+1,250):
        xx=510+scale*x
        line(xx,y+64,xx,y+320,'#cc423d' if x==500 else '#dce3ef','5 4' if x==500 else 'none')
        text(xx,y+342,str(x),12,'#bd342f' if x==500 else '#5e6f86',anchor='middle')
    for j,tag in enumerate(ids):
        r=[s for s in allrows[tag] if s.get('kind')==kind]
        assert len(r)==n and not any(s['error'] for s in r)
        wall=sum(s['wall'] for s in allrows[tag] if s.get('group')==kind)
        first=sum(s['ts'][0] for s in r)/n
        gaps=[max((b-a for a,b in zip(s['ts'],s['ts'][1:])),default=0) for s in r]
        yy=y+86+43*j
        col=colors[j]
        text(39,yy+5,variants[j],14,col,1)
        text(267,yy+5,f'{n/wall:.3f}',15,anchor='end')
        text(366,yy+5,f'{first:.0f} ms',14,anchor='end')
        text(474,yy+5,f'{sum(g>500 for g in gaps)}/{n}',14,anchor='end')
        if j==1:line(39,yy+21,1107,yy+21,'#b8c6d9','3 3')
        for i,(row,gap) in enumerate(zip(r,gaps)):
            assert gap*scale<=600
            px=510+gap*scale;py=yy+16*(2*((i*.618034+.5)%1)-1)
            title=escape(f"{tag} C{row['c']} #{row['i']} {gap:.1f} ms")
            svg.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3.1" fill="{col}" fill-opacity=".66"><title>{title}</title></circle>')
text(34,885,'First text is the mean after dispatch. Mixed throughput uses 96 completions divided by total group wall time.',13)
text(34,906,'Each dot represents one response. Vertical jitter separates overlapping observations. The two time axes differ.',13)
svg.append('</svg>')
s='\n'.join(svg)
fromstring(s)
Path('distribution.svg').write_text(s+'\n')

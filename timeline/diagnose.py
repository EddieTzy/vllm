import cv2,io,hashlib,numpy as np,av
from pathlib import Path
data=Path('/study/corrupted.mp4').read_bytes()
for m in 'ABBAABBA':
    stream=io.BytesIO(data)
    cap=cv2.VideoCapture(stream,cv2.CAP_FFMPEG,[])
    if m=='A':
        cap.set(cv2.CAP_PROP_POS_AVI_RATIO,1.)
        cap.grab()
        cap.set(cv2.CAP_PROP_POS_FRAMES,0)
    ok=[]
    for i in range(26):
        if cap.grab():
            ret,frame=cap.retrieve()
            if ret:ok.append((i,hashlib.sha256(frame).hexdigest()[:10]))
    if 'ref' not in globals():ref=dict(ok)
    print(m,len(ok),[i for i,h in ok if ref.get(i)!=h],hashlib.sha256(str(ok).encode()).hexdigest()[:12])
    cap.release()
for f in ['corrupted.mp4','media/draw.mp4','media/sample_demo_1.mp4']:
    with av.open('/study/'+f) as c:
        s=c.streams.video[0]
        try:
            b=av.bitstream.BitStreamFilterContext(s.name+'_mp4toannexb',s)
            for p in c.demux(s):
                if p.size:b.filter(p)
            print(f,'ok')
        except Exception as exc:print(f,type(exc),str(exc))

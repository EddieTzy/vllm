from concurrent.futures import ThreadPoolExecutor
import subprocess,hashlib,os,json
from pathlib import Path
ids='856857 3195394 3129671 3130284 854671 857195 852038 857251 855029 854925 3015510 3571264 3254012 3752531 1448735 854999 3209828 857134 857136 856973 853919 854008 855633 856356 857032 853870 854700 2098989 3045163 3041344 854782 3015493 3209298 3135811 3141209 856309'.split()
def fetch(i):
    url=f'https://www.pexels.com/download/video/{i}/'
    dst=Path(f'clips/p{i}.mp4')
    if not dst.exists():
        r=subprocess.run(['curl','--silent','-fL','--max-time','65','--max-filesize','90000000','-o',str(dst)+'.part','-w','%{http_code} %{content_type}',url],capture_output=True,text=True)
        if r.returncode or 'video/' not in r.stdout:
            print('skip',i,r.returncode,r.stdout,flush=True);return
        os.rename(str(dst)+'.part',dst)
    print('download',dst.name,url,dst.stat().st_size,hashlib.sha256(dst.read_bytes()).hexdigest(),flush=True)
with ThreadPoolExecutor(4) as e:list(e.map(fetch,ids))

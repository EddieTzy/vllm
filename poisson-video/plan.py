from pathlib import Path
import json,random
rng=random.Random(184621)
questions=[
('What is the main subject of this video?',96),
('Give this clip a short, descriptive title.',64),
('Is the camera moving? Explain briefly what you can see.',128),
('Describe the setting and the main activity for a viewer who cannot see the video.',192),
('What changes between the beginning and the end? Describe the progression in chronological order.',224),
('Write a detailed shot description for a film editor, including movement, lighting, composition, and any transitions. Stick to visible evidence.',256),
('画面里有哪些物体？',96),
('请简短概括视频内容。',80),
('视频中最引人注意的动作是什么？为什么？',128),
('这段视频适合配什么样的解说？写一段自然的中文旁白。',192),
('请分别描述前景和背景，说明镜头运动以及画面随时间发生的变化，不要猜测看不见的细节。',256),
('Suggest a search query that would retrieve this video.',64)]
groups={'small':[],'large':[],'over':[]}
for l in Path('meta.txt').read_text().splitlines():
 f,w,h,d,n,codec=l.split()
 groups['over' if int(n)>715827880 else 'large' if int(n)>=32*1024**2 else 'small'].append(f)
plan=[]
def group(kind,c,files,rate):
    rr=[];t=0
    for i,f in enumerate(files):
        if i:t+=rng.expovariate(rate)
        q,k=rng.choice(questions)
        rr.append(dict(clip=f,at=round(t,6),question=q,limit=k))
    plan.append(dict(kind=kind,c=c,rate=rate,requests=rr))
group('warm',4,['Moments01.mp4','Moments03.mp4','ssv202.webm','sample_demo_1.mp4'],12)
group('over',2,groups['over'],4)
for c,nsmall,nlarge,nmix in [(1,10,8,12),(4,16,12,20),(8,24,16,28),(16,40,25,48)]:
 for kind,n,rate in [('mix',nmix,4.5),('small',nsmall,11),('large',nlarge,2.7)]:
    if kind=='mix':
        nl=round(n/3)
        files=rng.sample(groups['large'],nl)+rng.sample(groups['small'],n-nl)
        rng.shuffle(files)
    else:files=rng.sample(groups[kind],n)
    group(kind,c,files,rate)
Path('plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=1))

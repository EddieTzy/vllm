import os,time,sys
pid=sys.argv[1]
p=f'/proc/{pid}/maps'
while os.path.exists(p):
    try:
        with open(p) as f:
            sizes=[int(x.split('-')[1].split()[0],16)-int(x.split('-')[0],16) for x in f if 'memfd:vllm-video' in x]
        if sizes:print(time.monotonic(),*sizes,flush=True)
    except (FileNotFoundError,ProcessLookupError):break
    time.sleep(.2)

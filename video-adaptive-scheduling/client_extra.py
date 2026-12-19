import asyncio
import hashlib
import json
import time
from pathlib import Path

import httpx

now = time.monotonic


async def main():
    async with httpx.AsyncClient(
        base_url="http://127.0.0.1:8000", timeout=300, trust_env=False
    ) as http:
        for g in json.loads(Path("/study/adaptive/traffic.json").read_text()):
            kind = g["kind"]
            cap = g["c"]
            sem = asyncio.Semaphore(cap)
            active = peak = 0
            start = now()

            async def send(i, item):
                nonlocal active, peak
                await asyncio.sleep(max(0, start + item["at"] - now()))
                arrival = now()
                async with sem:
                    active += 1
                    peak = max(active, peak)
                    files = item["clips"]
                    data = dict(
                        model="/study/model",
                        temperature=0,
                        stream=True,
                        stream_options={"include_usage": True},
                        max_tokens=item["limit"],
                        messages=[
                            dict(
                                role="user",
                                content=[
                                    dict(
                                        type="video_url",
                                        video_url=dict(
                                            url="file:///study/field/clips/" + f
                                        ),
                                    )
                                    for f in files
                                ]
                                + [dict(type="text", text=item["question"])],
                            )
                        ],
                    )
                    t = now()
                    rid = None
                    msg = ""
                    ts = []
                    usage = {}
                    err = ""
                    stop = None
                    try:
                        async with http.stream(
                            "POST", "/v1/chat/completions", json=data
                        ) as resp:
                            if resp.status_code != 200:
                                raise ValueError(
                                    str(resp.status_code)
                                    + " "
                                    + (await resp.aread())[:450].decode(
                                        errors="replace"
                                    )
                                )
                            async for x in resp.aiter_lines():
                                if not x.startswith("data: ") or x.endswith("[DONE]"):
                                    continue
                                z = json.loads(x[6:])
                                rid = rid or z.get("id")
                                if "error" in z:
                                    raise ValueError(str(z["error"])[:400])
                                if z.get("usage"):
                                    usage = z["usage"]
                                if z["choices"]:
                                    choice = z["choices"][0]
                                    stop = choice.get("finish_reason") or stop
                                    token = choice["delta"].get("content")
                                    if token:
                                        ts.append(round((now() - t) * 1000, 3))
                                        msg += token
                        if not ts or not usage or stop not in ("stop", "length"):
                            raise ValueError(
                                "missing text, usage or finish " + str(stop)
                            )
                    except Exception as e:
                        err = repr(e)[:500]
                    end = now()
                    active -= 1
                    print(
                        json.dumps(
                            dict(
                                rid=rid,
                                epoch=start,
                                kind=kind,
                                c=cap,
                                i=i,
                                clips=files,
                                mtype=item["type"],
                                at=item["at"],
                                start=t - start,
                                queue=t - arrival,
                                elapsed=end - t,
                                ts=ts,
                                usage=usage,
                                stop=stop,
                                answer=hashlib.sha256(msg.encode()).hexdigest(),
                                error=err,
                            )
                        ),
                        flush=True,
                    )
                    return int(not err)

            ok = sum(
                await asyncio.gather(*(send(i, q) for i, q in enumerate(g["requests"])))
            )
            wall = now() - start
            print(
                json.dumps(
                    dict(
                        group=kind,
                        c=cap,
                        peak=peak,
                        ok=ok,
                        n=len(g["requests"]),
                        wall=wall,
                    )
                ),
                flush=True,
            )


asyncio.run(main())

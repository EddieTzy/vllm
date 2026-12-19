# Qwen3-VL OpenCV worker return path, CPU diagnostic

Based on the same a6768a2ac runtime and media as [the HTTP study](../README.md). No model execution in this follow-up. Existing GPU services stayed online. CPU was shared with those services, each test container capped at eight CPU equivalents. The end of the targeted IPC run overlapped the startup of the mixed replay. Treat timings as exploratory.

## HTTP timing reconstruction

Run python tail/timeline.py from main-validation. Using the closed-loop client semaphore, reconstruct launches from completion order and durations, ignoring small startup and handoff gaps. Times in timeline.txt are relative to draw.mp4 launch, in ms (start, first content, latency). In independent mix125 B, three smaller clips returned first text around 3984–3985 ms with draw.mp4. In A, three other requests also clustered at 4015–4016 ms. No server phase timestamps were taken, so the P95 change cannot be assigned to IPC alone.

## Replay

Use the parent study layout, copy Python drivers to q3vl-profile/latest and run the matching shell files from the host home directory. Run python analyze.py here to reproduce report.txt. Each ROW gives group, variant, file, decoded bytes, parent submit, worker entry, worker decode done, parent result ready (ms relative to group start), RGB SHA256. W warms up the pool. The original frame budget handshake remains enabled. All transports in ipc.py and mix.py use stock OpenCV with no MP4 shortcut.

- replay.py compares stock A to the metadata shortcut B with approximate offsets. The original HTTP delay was not reproduced at these offsets.
- ipc.py shifts the three small requests by 0/650/1000 ms relative to rounded reconstructed offsets to probe contention. In group 5, Moments12.mp4 waited 596 ms before worker entry and spent 40 ms decoding. Two small rows from group 1 were excluded due to interleaved stdout. This is a sensitivity experiment.
- mix.py runs four concurrent CPU clients on all 46 files in shuffle 123 (A M Z) then 125 (Z M A). M and Z copy RGB buffers >=32 MiB to Linux memfd and pass a descriptor. M copies again at receipt. Z uses a private writable mapping. Only three files qualify (draw.mp4, pedestrians.avi and Big Buck Bunny). Each comparison verified 92/92 RGB hashes against stock.

| Mode | Sum of two group times (s) | Mean request (ms) | Mean large result return (ms) | P95 by shuffle (ms) |
|---|---:|---:|---:|---:|
| A stock | 8.909 | 236.76 | 713.50 | 1362 / 1573 |
| M copy at receipt | 7.511 | 196.35 | 286.50 | 1141 / 1366 |
| Z private mapping | 7.394 | 190.41 | 205.95 | 1106 / 1301 |

Group wall time includes file reads and full SHA256 scans, while individual request timing excludes both. Return time includes serialization, transfer, waiting and parent reconstruction. Z improved aggregate CPU replay throughput by 20.5%. This does not predict HTTP speedup. The mapped variant may defer page faults to the consumer. Two shuffles are insufficient to establish stable tail behavior.

Diagnostic code only. Before upstream consideration, test real HTTP requests and consumer lifetime, descriptor cleanup on cancellation and worker exit, memory limits, descriptor validation, immutability, process isolation and portable fallback. Do not deploy this prototype as-is.

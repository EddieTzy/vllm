# CPU scheduling replay

Real scheduler, synthetic sampling. These counts measure steps and cannot be translated to milliseconds. Each row combines three runs of the mixed scenario with 97 requests per run. A heavy step here includes at least one eligible decode and encoder work equivalent to at least half the configured step token budget. This cutoff is used only for reporting. Each skipped decoder counts once for each scheduling tick it misses. First token means the first sampling *dispatch*, before any result or network delay.

## test4.out

| Arm | Token budget | FIFO depth | Total ticks | Heavy steps | P95 prefill on heavy steps | Misses | Text P95 to first | Single P95 to first | Multi P95 to first |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| base | 2048 | 2 | 1848 | 207 | 2046 | 3277 | 324 | 397 | 416 |
| paced | 2048 | 2 | 1938 | 169 | 1365 | 0 | 336 | 433 | 446 |
| base | 4096 | 1 | 1144 | 222 | 4091 | 781 | 139 | 150 | 161 |
| paced | 4096 | 1 | 1212 | 205 | 1792 | 0 | 155 | 184 | 196 |
| base | 8192 | 2 | 958 | 220 | 8187 | 75 | 92 | 92 | 98 |
| paced | 8192 | 2 | 1013 | 208 | 2560 | 0 | 105 | 106 | 118 |
| base | 16384 | 3 | 937 | 221 | 16371 | 0 | 84 | 85 | 89 |
| paced | 16384 | 3 | 1013 | 187 | 6690 | 0 | 101 | 104 | 117 |

## test5.out

| Arm | Token budget | FIFO depth | Total ticks | Heavy steps | P95 prefill on heavy steps | Misses | Text P95 to first | Single P95 to first | Multi P95 to first |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| base | 2048 | 2 | 1848 | 207 | 2046 | 3277 | 324 | 397 | 416 |
| paced | 2048 | 2 | 2016 | 159 | 16 | 0 | 346 | 428 | 493 |
| base | 4096 | 1 | 1144 | 222 | 4091 | 781 | 139 | 150 | 161 |
| paced | 4096 | 1 | 1266 | 190 | 1446 | 0 | 169 | 195 | 210 |
| base | 8192 | 2 | 958 | 220 | 8187 | 75 | 92 | 92 | 98 |
| paced | 8192 | 2 | 1015 | 208 | 1139 | 0 | 107 | 106 | 118 |
| base | 16384 | 3 | 937 | 221 | 16371 | 0 | 84 | 85 | 89 |
| paced | 16384 | 3 | 963 | 210 | 5906 | 0 | 94 | 92 | 101 |

## test6.out

| Arm | Token budget | FIFO depth | Total ticks | Heavy steps | P95 prefill on heavy steps | Misses | Text P95 to first | Single P95 to first | Multi P95 to first |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| base | 2048 | 2 | 1848 | 207 | 2046 | 3277 | 324 | 397 | 416 |
| paced | 2048 | 2 | 7732 | 68 | 16 | 0 | 1632 | 2164 | 2318 |
| base | 4096 | 1 | 1144 | 222 | 4091 | 781 | 139 | 150 | 161 |
| paced | 4096 | 1 | 4008 | 104 | 1206 | 0 | 782 | 1121 | 1214 |
| base | 8192 | 2 | 958 | 220 | 8187 | 75 | 92 | 92 | 98 |
| paced | 8192 | 2 | 1516 | 142 | 1143 | 0 | 220 | 276 | 325 |
| base | 16384 | 3 | 937 | 221 | 16371 | 0 | 84 | 85 | 89 |
| paced | 16384 | 3 | 984 | 198 | 5898 | 0 | 99 | 98 | 108 |

## test7.out

| Arm | Token budget | FIFO depth | Total ticks | Heavy steps | P95 prefill on heavy steps | Misses | Text P95 to first | Single P95 to first | Multi P95 to first |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| base | 2048 | 2 | 1848 | 207 | 2046 | 3277 | 324 | 397 | 416 |
| paced | 2048 | 2 | 2801 | 123 | 16 | 0 | 376 | 697 | 790 |
| base | 4096 | 1 | 1144 | 222 | 4091 | 781 | 139 | 150 | 161 |
| paced | 4096 | 1 | 1641 | 154 | 1449 | 0 | 231 | 321 | 352 |
| base | 8192 | 2 | 958 | 220 | 8187 | 75 | 92 | 92 | 98 |
| paced | 8192 | 2 | 1133 | 184 | 1140 | 0 | 139 | 156 | 159 |
| base | 16384 | 3 | 937 | 221 | 16371 | 0 | 84 | 85 | 89 |
| paced | 16384 | 3 | 984 | 196 | 5898 | 0 | 99 | 97 | 109 |

## b64.out

| Arm | Token budget | FIFO depth | Total ticks | Heavy steps | P95 prefill on heavy steps | Misses | Text P95 to first | Single P95 to first | Multi P95 to first |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| base | 8192 | 2 | 958 | 220 | 8187 | 75 | 92 | 92 | 98 |
| paced | 8192 | 2 | 1015 | 209 | 1139 | 0 | 105 | 106 | 118 |

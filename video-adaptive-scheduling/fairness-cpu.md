# CPU scheduling replay

Real scheduler, synthetic sampling. These counts measure steps and cannot be translated to milliseconds. Each row combines three runs of the mixed scenario with 97 requests per run. A heavy step here includes at least one eligible decode and encoder work equivalent to at least half the configured step token budget. This cutoff is used only for reporting. Each skipped decoder counts once for each scheduling tick it misses. First token means the first sampling *dispatch*, before any result or network delay.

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

## test8.out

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

## test9.out

| Arm | Token budget | FIFO depth | Total ticks | Heavy steps | P95 prefill on heavy steps | Misses | Text P95 to first | Single P95 to first | Multi P95 to first |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| base | 2048 | 2 | 1848 | 207 | 2046 | 3277 | 324 | 397 | 416 |
| paced | 2048 | 2 | 1873 | 194 | 2045 | 0 | 328 | 399 | 428 |
| base | 4096 | 1 | 1144 | 222 | 4091 | 781 | 139 | 150 | 161 |
| paced | 4096 | 1 | 1206 | 203 | 4086 | 0 | 71 | 184 | 200 |
| base | 8192 | 2 | 958 | 220 | 8187 | 75 | 92 | 92 | 98 |
| paced | 8192 | 2 | 1120 | 201 | 3723 | 0 | 31 | 156 | 159 |
| base | 16384 | 3 | 937 | 221 | 16371 | 0 | 84 | 85 | 89 |
| paced | 16384 | 3 | 1122 | 180 | 2727 | 0 | 34 | 154 | 157 |

## test10.out

| Arm | Token budget | FIFO depth | Total ticks | Heavy steps | P95 prefill on heavy steps | Misses | Text P95 to first | Single P95 to first | Multi P95 to first |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| base | 2048 | 2 | 1848 | 207 | 2046 | 3277 | 324 | 397 | 416 |
| paced | 2048 | 2 | 1871 | 199 | 2044 | 0 | 331 | 395 | 449 |
| base | 4096 | 1 | 1144 | 222 | 4091 | 781 | 139 | 150 | 161 |
| paced | 4096 | 1 | 1221 | 209 | 4087 | 0 | 160 | 201 | 202 |
| base | 8192 | 2 | 958 | 220 | 8187 | 75 | 92 | 92 | 98 |
| paced | 8192 | 2 | 1126 | 198 | 4145 | 0 | 133 | 157 | 161 |
| base | 16384 | 3 | 937 | 221 | 16371 | 0 | 84 | 85 | 89 |
| paced | 16384 | 3 | 1138 | 174 | 2728 | 0 | 137 | 158 | 162 |

## test11.out

| Arm | Token budget | FIFO depth | Total ticks | Heavy steps | P95 prefill on heavy steps | Misses | Text P95 to first | Single P95 to first | Multi P95 to first |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| base | 2048 | 2 | 1848 | 207 | 2046 | 3277 | 324 | 397 | 416 |
| paced | 2048 | 2 | 1871 | 199 | 2044 | 0 | 331 | 395 | 449 |
| base | 4096 | 1 | 1144 | 222 | 4091 | 781 | 139 | 150 | 161 |
| paced | 4096 | 1 | 1221 | 209 | 4087 | 0 | 160 | 201 | 202 |
| base | 8192 | 2 | 958 | 220 | 8187 | 75 | 92 | 92 | 98 |
| paced | 8192 | 2 | 1126 | 198 | 4145 | 0 | 133 | 157 | 161 |
| base | 16384 | 3 | 937 | 221 | 16371 | 0 | 84 | 85 | 89 |
| paced | 16384 | 3 | 1138 | 174 | 2728 | 0 | 137 | 158 | 162 |

## test12.out

| Arm | Token budget | FIFO depth | Total ticks | Heavy steps | P95 prefill on heavy steps | Misses | Text P95 to first | Single P95 to first | Multi P95 to first |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| base | 2048 | 2 | 1848 | 207 | 2046 | 3277 | 324 | 397 | 416 |
| paced | 2048 | 2 | 1871 | 199 | 2044 | 0 | 331 | 395 | 449 |
| base | 4096 | 1 | 1144 | 222 | 4091 | 781 | 139 | 150 | 161 |
| paced | 4096 | 1 | 1195 | 217 | 4087 | 0 | 165 | 182 | 191 |
| base | 8192 | 2 | 958 | 220 | 8187 | 75 | 92 | 92 | 98 |
| paced | 8192 | 2 | 1080 | 206 | 4188 | 0 | 121 | 135 | 143 |
| base | 16384 | 3 | 937 | 221 | 16371 | 0 | 84 | 85 | 89 |
| paced | 16384 | 3 | 1049 | 188 | 2728 | 0 | 108 | 112 | 125 |

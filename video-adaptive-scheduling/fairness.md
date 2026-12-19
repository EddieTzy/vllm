# Queue and progress checks

All values in milliseconds except counts. The first group covers all 225 requests per arm. Subgroups below it cover the 104 competing requests. The frontend interval includes HTTP processing, media fetch, decoding, prompt preparation, and handoff to the engine. Engine admission wait covers add_request to the first nonempty scheduling decision. It excludes the client concurrency semaphore. A later admission is counted only if a strictly later engine arrival is scheduled strictly earlier. A missed step is a scheduling decision for other work between successive sampling dispatches for the same response. Simultaneous work and asynchronous copies can overlap. This is a host timeline, not a measure of individual GPU kernel durations.

| Type | Arm | N | Frontend avg | P95 | Max | Admission avg | P95 | Max | Max later admissions | Missed steps |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| all | Z50 | 225 | 967.8 | 4,033.6 | 12,577.6 | 30.2 | 238.2 | 1,415.8 | 2 | 0 |
| all | X50 | 225 | 1,021.3 | 4,228.9 | 14,192.7 | 75.3 | 584.3 | 3,447.1 | 2 | 0 |
| all | X60 | 225 | 978.6 | 4,140.5 | 13,908.5 | 83.2 | 384.8 | 3,087.8 | 2 | 0 |
| all | X70 | 225 | 984.9 | 4,452.5 | 14,362.7 | 65.7 | 396.2 | 2,316.0 | 2 | 0 |
| compete | Z50 | 104 | 568.4 | 2,043.9 | 2,519.7 | 52.5 | 430.3 | 1,415.8 | 1 | 0 |
| compete | X50 | 104 | 562.5 | 1,868.7 | 2,627.4 | 137.7 | 782.2 | 3,447.1 | 1 | 0 |
| compete | X60 | 104 | 512.9 | 1,846.1 | 2,449.4 | 162.5 | 1,165.0 | 3,087.8 | 2 | 0 |
| compete | X70 | 104 | 517.4 | 1,792.8 | 2,572.8 | 123.2 | 854.2 | 2,316.0 | 2 | 0 |
| text | Z50 | 39 | 39.1 | 202.5 | 609.1 | 7.8 | 0.6 | 290.8 | 0 | 0 |
| text | X50 | 39 | 42.9 | 404.4 | 457.7 | 21.2 | 279.3 | 294.0 | 0 | 0 |
| text | X60 | 39 | 33.7 | 235.7 | 259.4 | 4.9 | 81.1 | 96.6 | 0 | 0 |
| text | X70 | 39 | 49.7 | 413.7 | 417.3 | 10.1 | 101.5 | 281.2 | 0 | 0 |
| single | Z50 | 26 | 643.2 | 1,621.5 | 1,894.3 | 83.5 | 562.3 | 608.5 | 0 | 0 |
| single | X50 | 26 | 566.8 | 1,562.2 | 1,796.5 | 108.4 | 782.2 | 792.8 | 0 | 0 |
| single | X60 | 26 | 568.9 | 1,629.0 | 1,785.9 | 287.7 | 1,906.8 | 2,472.4 | 2 | 0 |
| single | X70 | 26 | 557.8 | 1,754.7 | 1,760.8 | 278.0 | 1,784.2 | 2,316.0 | 2 | 0 |
| double | Z50 | 26 | 1,091.4 | 2,412.5 | 2,519.7 | 114.0 | 586.1 | 1,415.8 | 1 | 0 |
| double | X50 | 26 | 1,110.1 | 2,573.8 | 2,627.4 | 349.5 | 1,037.1 | 3,447.1 | 1 | 0 |
| double | X60 | 26 | 992.8 | 2,137.5 | 2,449.4 | 342.9 | 1,844.7 | 3,087.8 | 2 | 0 |
| double | X70 | 26 | 990.3 | 2,203.6 | 2,572.8 | 173.4 | 916.5 | 1,736.0 | 1 | 0 |
| triple | Z50 | 13 | 960.2 | 2,157.9 | 2,157.9 | 1.4 | 2.7 | 2.7 | 0 | 0 |
| triple | X50 | 13 | 1,017.3 | 2,272.8 | 2,272.8 | 122.0 | 584.3 | 584.3 | 0 | 0 |
| triple | X60 | 13 | 878.9 | 1,867.3 | 1,867.3 | 24.3 | 221.6 | 221.6 | 0 | 0 |
| triple | X70 | 13 | 894.1 | 1,771.5 | 1,771.5 | 52.2 | 396.2 | 396.2 | 0 | 0 |
| multi | Z50 | 39 | 1,047.7 | 2,412.5 | 2,519.7 | 76.5 | 586.1 | 1,415.8 | 1 | 0 |
| multi | X50 | 39 | 1,079.2 | 2,573.8 | 2,627.4 | 273.7 | 1,037.1 | 3,447.1 | 1 | 0 |
| multi | X60 | 39 | 954.8 | 2,137.5 | 2,449.4 | 236.7 | 1,844.7 | 3,087.8 | 2 | 0 |
| multi | X70 | 39 | 958.3 | 2,203.6 | 2,572.8 | 133.0 | 916.5 | 1,736.0 | 1 | 0 |

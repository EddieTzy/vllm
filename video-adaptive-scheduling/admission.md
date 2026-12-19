# Queue and progress checks

All values in milliseconds except counts. The first group covers all 225 requests per arm. Subgroups below it cover the 104 competing requests. The frontend interval includes HTTP processing, media fetch, decoding, prompt preparation, and handoff to the engine. Engine admission wait covers add_request to the first nonempty scheduling decision. It excludes the client concurrency semaphore. A later admission is counted only if a strictly later engine arrival is scheduled strictly earlier. A missed step is a scheduling decision for other work between successive sampling dispatches for the same response. Simultaneous work and asynchronous copies can overlap. This is a host timeline, not a measure of individual GPU kernel durations.

| Type | Arm | N | Frontend avg | P95 | Max | Admission avg | P95 | Max | Max later admissions | Missed steps |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| all | Z50 | 225 | 967.8 | 4,033.6 | 12,577.6 | 30.2 | 238.2 | 1,415.8 | 2 | 0 |
| all | Z51 | 225 | 1,003.2 | 4,566.2 | 14,361.7 | 29.5 | 222.8 | 972.3 | 2 | 1 |
| all | X70 | 225 | 984.9 | 4,452.5 | 14,362.7 | 65.7 | 396.2 | 2,316.0 | 2 | 0 |
| all | X110 | 225 | 1,062.6 | 4,671.4 | 14,940.9 | 57.4 | 579.9 | 1,030.3 | 1 | 0 |
| all | X120 | 225 | 962.7 | 3,834.9 | 13,090.1 | 55.7 | 455.3 | 1,243.6 | 2 | 0 |
| compete | Z50 | 104 | 568.4 | 2,043.9 | 2,519.7 | 52.5 | 430.3 | 1,415.8 | 1 | 0 |
| compete | Z51 | 104 | 548.9 | 1,820.3 | 2,498.9 | 59.4 | 545.5 | 972.3 | 1 | 1 |
| compete | X70 | 104 | 517.4 | 1,792.8 | 2,572.8 | 123.2 | 854.2 | 2,316.0 | 2 | 0 |
| compete | X110 | 104 | 511.0 | 1,759.4 | 2,458.4 | 98.8 | 802.8 | 1,030.3 | 0 | 0 |
| compete | X120 | 104 | 530.7 | 1,954.2 | 2,402.5 | 101.9 | 659.5 | 1,243.6 | 0 | 0 |
| text | Z50 | 39 | 39.1 | 202.5 | 609.1 | 7.8 | 0.6 | 290.8 | 0 | 0 |
| text | Z51 | 39 | 55.7 | 639.6 | 851.4 | 7.7 | 1.6 | 286.7 | 0 | 1 |
| text | X70 | 39 | 49.7 | 413.7 | 417.3 | 10.1 | 101.5 | 281.2 | 0 | 0 |
| text | X110 | 39 | 31.3 | 139.5 | 311.4 | 0.4 | 1.6 | 2.3 | 0 | 0 |
| text | X120 | 39 | 37.7 | 239.6 | 342.8 | 6.8 | 0.8 | 251.3 | 0 | 0 |
| single | Z50 | 26 | 643.2 | 1,621.5 | 1,894.3 | 83.5 | 562.3 | 608.5 | 0 | 0 |
| single | Z51 | 26 | 610.9 | 1,749.2 | 1,809.5 | 113.0 | 729.2 | 784.9 | 1 | 0 |
| single | X70 | 26 | 557.8 | 1,754.7 | 1,760.8 | 278.0 | 1,784.2 | 2,316.0 | 2 | 0 |
| single | X110 | 26 | 591.2 | 1,803.1 | 1,804.3 | 201.3 | 945.3 | 1,030.3 | 0 | 0 |
| single | X120 | 26 | 587.3 | 1,664.0 | 1,883.6 | 200.5 | 977.9 | 1,243.6 | 0 | 0 |
| double | Z50 | 26 | 1,091.4 | 2,412.5 | 2,519.7 | 114.0 | 586.1 | 1,415.8 | 1 | 0 |
| double | Z51 | 26 | 1,043.6 | 2,395.4 | 2,498.9 | 112.6 | 585.2 | 972.3 | 0 | 0 |
| double | X70 | 26 | 990.3 | 2,203.6 | 2,572.8 | 173.4 | 916.5 | 1,736.0 | 1 | 0 |
| double | X110 | 26 | 963.1 | 2,040.0 | 2,458.4 | 167.7 | 693.6 | 840.2 | 0 | 0 |
| double | X120 | 26 | 1,026.0 | 2,079.7 | 2,402.5 | 155.6 | 664.0 | 1,134.1 | 0 | 0 |
| triple | Z50 | 13 | 960.2 | 2,157.9 | 2,157.9 | 1.4 | 2.7 | 2.7 | 0 | 0 |
| triple | Z51 | 13 | 914.9 | 2,176.3 | 2,176.3 | 1.2 | 1.7 | 1.7 | 0 | 0 |
| triple | X70 | 13 | 894.1 | 1,771.5 | 1,771.5 | 52.2 | 396.2 | 396.2 | 0 | 0 |
| triple | X110 | 13 | 885.6 | 1,808.6 | 1,808.6 | 51.1 | 333.2 | 333.2 | 0 | 0 |
| triple | X120 | 13 | 905.7 | 1,954.2 | 1,954.2 | 83.0 | 392.9 | 392.9 | 0 | 0 |
| multi | Z50 | 39 | 1,047.7 | 2,412.5 | 2,519.7 | 76.5 | 586.1 | 1,415.8 | 1 | 0 |
| multi | Z51 | 39 | 1,000.7 | 2,395.4 | 2,498.9 | 75.5 | 585.2 | 972.3 | 0 | 0 |
| multi | X70 | 39 | 958.3 | 2,203.6 | 2,572.8 | 133.0 | 916.5 | 1,736.0 | 1 | 0 |
| multi | X110 | 39 | 937.3 | 2,040.0 | 2,458.4 | 128.8 | 693.6 | 840.2 | 0 | 0 |
| multi | X120 | 39 | 985.9 | 2,079.7 | 2,402.5 | 131.4 | 664.0 | 1,134.1 | 0 | 0 |

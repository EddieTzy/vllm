# Mean time to first text in milliseconds

The frontend ends at engine admission to the waiting queue. Wait runs from there to first scheduling. The last stage includes running the model, obtaining a nonempty text response, and delivering it to the local HTTP client. All three components are averaged over the same responses. The client concurrency semaphore precedes these intervals. Timings use local monotonic clocks.

| Group | Arm | N | Frontend | Wait | Scheduled to first text | HTTP to first text |
|---|---|---|---|---|---|---|
| all | Z50 | 225 | 967.8 | 30.2 | 478.4 | 1476.4 |
| all | Z51 | 225 | 1003.2 | 29.5 | 475.5 | 1508.2 |
| all | X70 | 225 | 984.9 | 65.7 | 477.6 | 1528.2 |
| all | X110 | 225 | 1062.6 | 57.4 | 485.4 | 1605.3 |
| all | X120 | 225 | 962.7 | 55.7 | 495.3 | 1513.7 |
| large | Z50 | 25 | 4916.5 | 47.9 | 1285.0 | 6249.5 |
| large | Z51 | 25 | 5352.0 | 10.0 | 1027.7 | 6389.7 |
| large | X70 | 25 | 5304.8 | 37.0 | 1212.9 | 6554.7 |
| large | X110 | 25 | 6108.5 | 100.6 | 1318.3 | 7527.4 |
| large | X120 | 25 | 5003.1 | 45.8 | 1293.1 | 6342.1 |
| mix | Z50 | 96 | 372.3 | 1.5 | 188.2 | 562.0 |
| mix | Z51 | 96 | 362.8 | 2.2 | 211.8 | 576.7 |
| mix | X70 | 96 | 366.2 | 11.0 | 181.4 | 558.7 |
| mix | X110 | 96 | 346.0 | 1.3 | 205.4 | 552.6 |
| mix | X120 | 96 | 378.6 | 8.2 | 204.2 | 591.0 |
| compete | Z50 | 104 | 568.4 | 52.5 | 552.4 | 1173.2 |
| compete | Z51 | 104 | 548.9 | 59.4 | 586.3 | 1194.6 |
| compete | X70 | 104 | 517.4 | 123.2 | 574.3 | 1214.9 |
| compete | X110 | 104 | 511.0 | 98.8 | 543.6 | 1153.4 |
| compete | X120 | 104 | 530.7 | 101.9 | 572.1 | 1204.7 |
| text | Z50 | 39 | 39.1 | 7.8 | 110.9 | 157.8 |
| text | Z51 | 39 | 55.7 | 7.7 | 120.9 | 184.4 |
| text | X70 | 39 | 49.7 | 10.1 | 78.4 | 138.2 |
| text | X110 | 39 | 31.3 | 0.4 | 92.2 | 123.9 |
| text | X120 | 39 | 37.7 | 6.8 | 109.1 | 153.6 |
| single | Z50 | 26 | 643.2 | 83.5 | 290.8 | 1017.5 |
| single | Z51 | 26 | 610.9 | 113.0 | 380.0 | 1103.9 |
| single | X70 | 26 | 557.8 | 278.0 | 305.8 | 1141.5 |
| single | X110 | 26 | 591.2 | 201.3 | 308.5 | 1101.0 |
| single | X120 | 26 | 587.3 | 200.5 | 303.9 | 1091.6 |
| multi | Z50 | 39 | 1047.7 | 76.5 | 1168.3 | 2292.4 |
| multi | Z51 | 39 | 1000.7 | 75.5 | 1189.1 | 2265.3 |
| multi | X70 | 39 | 958.3 | 133.0 | 1249.3 | 2340.5 |
| multi | X110 | 39 | 937.3 | 128.8 | 1151.8 | 2217.9 |
| multi | X120 | 39 | 985.9 | 131.4 | 1213.9 | 2331.2 |

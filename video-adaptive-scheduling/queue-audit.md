# First scheduling decision by input class

The 104 competing prompts include text, one video and multiple videos. Wait is host add-request to first nonempty dispatch of that request. Delayed counts requests that waited through at least one recorded nonempty batch. Passed counts requests where a strictly later engine arrival was scheduled strictly earlier. The three time columns before TTFT describe the same request at the reported admission P95. They are not independent quantiles.

| Arm | Group | N | Delayed | Passed | Max passed by | Admission P95 ms | Case (C, index) | Frontend ms | Wait ms | After admission ms | TTFT ms |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Z50 | all | 104 | 11 | 1 | 1 | 430.3 | C16, 6 | 2273.1 | 430.3 | 789.0 | 3492.4 |
| Z51 | all | 104 | 15 | 1 | 1 | 545.5 | C8, 7 | 638.5 | 545.5 | 518.6 | 1702.6 |
| X70 | all | 104 | 15 | 5 | 2 | 854.2 | C16, 12 | 551.5 | 854.2 | 240.5 | 1646.2 |
| X110 | all | 104 | 16 | 0 | 0 | 802.8 | C16, 14 | 1804.3 | 802.8 | 568.0 | 3175.1 |
| X120 | all | 104 | 18 | 0 | 0 | 659.5 | C8, 1 | 576.1 | 659.5 | 485.4 | 1721.0 |
| Z50 | text | 39 | 1 | 0 | 0 | 0.6 | C16, 15 | 202.5 | 0.6 | 1354.2 | 1557.2 |
| Z51 | text | 39 | 1 | 0 | 0 | 1.6 | C16, 13 | 13.4 | 1.6 | 284.8 | 299.8 |
| X70 | text | 39 | 2 | 0 | 0 | 101.5 | C8, 25 | 391.8 | 101.5 | 331.3 | 824.6 |
| X110 | text | 39 | 0 | 0 | 0 | 1.6 | C16, 15 | 127.4 | 1.6 | 606.4 | 735.4 |
| X120 | text | 39 | 1 | 0 | 0 | 0.8 | C16, 15 | 212.8 | 0.8 | 644.8 | 858.4 |
| Z50 | single | 26 | 5 | 0 | 0 | 562.3 | C16, 12 | 1249.7 | 562.3 | 224.8 | 2036.9 |
| Z51 | single | 26 | 7 | 1 | 1 | 729.2 | C16, 11 | 1276.0 | 729.2 | 303.8 | 2309.0 |
| X70 | single | 26 | 6 | 3 | 2 | 1784.2 | C16, 11 | 981.0 | 1784.2 | 474.8 | 3240.0 |
| X110 | single | 26 | 6 | 0 | 0 | 945.3 | C16, 11 | 1106.4 | 945.3 | 259.4 | 2311.2 |
| X120 | single | 26 | 8 | 0 | 0 | 977.9 | C16, 12 | 473.1 | 977.9 | 574.2 | 2025.2 |
| Z50 | multi | 39 | 5 | 1 | 1 | 586.1 | C8, 1 | 635.7 | 586.1 | 553.6 | 1775.4 |
| Z51 | multi | 39 | 7 | 0 | 0 | 585.2 | C8, 1 | 634.0 | 585.2 | 545.2 | 1764.5 |
| X70 | multi | 39 | 7 | 2 | 1 | 916.5 | C16, 10 | 673.5 | 916.5 | 480.8 | 2070.9 |
| X110 | multi | 39 | 10 | 0 | 0 | 693.6 | C16, 6 | 1759.4 | 693.6 | 754.1 | 3207.1 |
| X120 | multi | 39 | 9 | 0 | 0 | 664.0 | C16, 6 | 2067.5 | 664.0 | 834.6 | 3566.1 |
| Z50 | double | 26 | 5 | 1 | 1 | 586.1 | C8, 1 | 635.7 | 586.1 | 553.6 | 1775.4 |
| Z51 | double | 26 | 7 | 0 | 0 | 585.2 | C8, 1 | 634.0 | 585.2 | 545.2 | 1764.5 |
| X70 | double | 26 | 5 | 2 | 1 | 916.5 | C16, 10 | 673.5 | 916.5 | 480.8 | 2070.9 |
| X110 | double | 26 | 8 | 0 | 0 | 693.6 | C16, 6 | 1759.4 | 693.6 | 754.1 | 3207.1 |
| X120 | double | 26 | 6 | 0 | 0 | 664.0 | C16, 6 | 2067.5 | 664.0 | 834.6 | 3566.1 |
| Z50 | triple | 13 | 0 | 0 | 0 | 2.7 | C16, 36 | 980.9 | 2.7 | 2198.5 | 3182.2 |
| Z51 | triple | 13 | 0 | 0 | 0 | 1.7 | C16, 23 | 575.9 | 1.7 | 1559.9 | 2137.5 |
| X70 | triple | 13 | 2 | 0 | 0 | 396.2 | C8, 24 | 694.5 | 396.2 | 1642.9 | 2733.6 |
| X110 | triple | 13 | 2 | 0 | 0 | 333.2 | C16, 21 | 1808.6 | 333.2 | 1916.3 | 4058.1 |
| X120 | triple | 13 | 3 | 0 | 0 | 392.9 | C16, 36 | 882.4 | 392.9 | 3828.7 | 5104.0 |

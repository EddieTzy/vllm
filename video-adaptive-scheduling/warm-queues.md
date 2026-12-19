# Warm-prefix CPU checks

Each policy gets 27 runs per pattern and 216 video admissions per pattern. Wait columns are measured in scheduling ticks. Passed counts requests with at least one strictly later arrival dispatched earlier. The last column counts entire trials matching stock on all 16 scored admissions and encoder work, including the item IDs and dispatch ticks. Eight additional active text streams per trial are checked for missed decode steps.

| Cases | Policy | Video P95 | Video max | Passed | Worst pass count | Text P95 | Encoder items | Matched trials |
|---|---|---|---|---|---|---|---|---|
| cachetest | base | 0 | 1 | 0 | 0 | 0 | 60 | 27 |
| cachetest | 7 | 1 | 2 | 1 | 1 | 0 | 60 | 21 |
| cachetest | 8 | 0 | 1 | 0 | 0 | 1 | 60 | 21 |
| cachetest | 9 | 0 | 1 | 0 | 0 | 0 | 60 | 27 |
| cachetest | 10 | 0 | 1 | 0 | 0 | 0 | 60 | 27 |
| cachetest | 11 | 0 | 1 | 0 | 0 | 0 | 60 | 27 |
| cachetest | 12 | 0 | 1 | 0 | 0 | 0 | 60 | 27 |
| burst | base | 1 | 1 | 0 | 0 | 0 | 132 | 27 |
| burst | 7 | 4 | 5 | 79 | 7 | 1 | 102 | 0 |
| burst | 8 | 3 | 4 | 12 | 2 | 2 | 147 | 3 |
| burst | 9 | 1 | 1 | 0 | 0 | 0 | 132 | 27 |
| burst | 10 | 2 | 3 | 0 | 0 | 1 | 141 | 15 |
| burst | 11 | 1 | 1 | 0 | 0 | 0 | 132 | 27 |
| burst | 12 | 1 | 1 | 0 | 0 | 0 | 132 | 27 |

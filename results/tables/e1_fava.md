# E1: what the extractor did with the marked errors, fava

889 error spans in 201 responses, from 273 annotations. Shares are in percent. 10000 bootstrap resamples of the responses, seed 595.

## 1. All errors

| Unit | N | Kept | Corrected | Dropped | 95% interval of dropped |
| --- | ---: | ---: | ---: | ---: | ---: |
| Spans | 889 | 87.3 | 0.0 | 12.7 | [9.7, 16.0] |
| Errors (overlapping spans merged) | 752 | 87.6 | 0.0 | 12.4 | [9.3, 15.7] |

## 2. By error type

| Error type | N | Kept | Corrected | Dropped | 95% interval of dropped |
| --- | ---: | ---: | ---: | ---: | ---: |
| entity | 343 | 94.5 | 0.0 | 5.5 | [3.0, 8.5] |
| relation | 28 | 82.1 | 0.0 | 17.9 | [4.8, 33.3] |
| contradictory | 156 | 86.5 | 0.0 | 13.5 | [5.8, 23.0] |
| invented | 114 | 97.4 | 0.0 | 2.6 | [0.0, 6.0] |
| subjective | 114 | 59.6 | 0.0 | 40.4 | [30.3, 51.4] |
| unverifiable | 134 | 85.8 | 0.0 | 14.2 | [6.4, 22.5] |

## 3. By span length

| Span | N | Kept | Corrected | Dropped | 95% interval of dropped |
| --- | ---: | ---: | ---: | ---: | ---: |
| Detail (at most 3 content words) | 373 | 89.5 | 0.0 | 10.5 | [7.1, 14.2] |
| Statement | 516 | 85.7 | 0.0 | 14.3 | [10.1, 19.0] |

## 4. By generator

| Generator | N | Kept | Corrected | Dropped | 95% interval of dropped |
| --- | ---: | ---: | ---: | ---: | ---: |
| chatgpt | 406 | 83.5 | 0.0 | 16.5 | [11.2, 22.4] |
| llama | 483 | 90.5 | 0.0 | 9.5 | [6.4, 12.8] |

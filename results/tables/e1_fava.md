# E1: what the extractor did with the marked errors, fava

889 error spans in 201 responses, from 273 annotations. Shares are in percent. 10000 bootstrap resamples of the responses, seed 595.

## 1. All errors

| Unit | N | Kept | Corrected | Dropped | 95% interval of dropped |
| --- | ---: | ---: | ---: | ---: | ---: |
| Spans | 889 | 83.8 | 0.0 | 16.2 | [12.1, 20.7] |
| Errors (overlapping spans merged) | 752 | 84.7 | 0.0 | 15.3 | [11.5, 19.5] |

## 2. By error type

| Error type | N | Kept | Corrected | Dropped | 95% interval of dropped |
| --- | ---: | ---: | ---: | ---: | ---: |
| entity | 343 | 92.7 | 0.0 | 7.3 | [4.2, 11.0] |
| relation | 28 | 82.1 | 0.0 | 17.9 | [4.8, 33.3] |
| contradictory | 156 | 74.4 | 0.0 | 25.6 | [12.5, 41.1] |
| invented | 114 | 96.5 | 0.0 | 3.5 | [0.8, 6.8] |
| subjective | 114 | 59.6 | 0.0 | 40.4 | [30.3, 51.4] |
| unverifiable | 134 | 82.1 | 0.0 | 17.9 | [8.4, 28.4] |

## 3. By span length

| Span | N | Kept | Corrected | Dropped | 95% interval of dropped |
| --- | ---: | ---: | ---: | ---: | ---: |
| Detail (at most 3 content words) | 373 | 87.9 | 0.0 | 12.1 | [8.2, 16.3] |
| Statement | 516 | 80.8 | 0.0 | 19.2 | [13.5, 25.3] |

## 4. By generator

| Generator | N | Kept | Corrected | Dropped | 95% interval of dropped |
| --- | ---: | ---: | ---: | ---: | ---: |
| chatgpt | 406 | 76.8 | 0.0 | 23.2 | [15.4, 31.5] |
| llama | 483 | 89.6 | 0.0 | 10.4 | [7.1, 13.7] |

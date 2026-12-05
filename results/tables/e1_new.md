# E1: what the extractor did with the marked errors, new

1252 error spans in 67 responses, from 116 annotations. Shares are in percent. 10000 bootstrap resamples of the responses, seed 595.

## 1. All errors

| Unit | N | Kept | Corrected | Dropped | 95% interval of dropped |
| --- | ---: | ---: | ---: | ---: | ---: |
| Spans | 1252 | 75.2 | 0.0 | 24.8 | [17.5, 31.8] |
| Errors (overlapping spans merged) | 769 | 74.1 | 0.0 | 25.9 | [17.6, 33.4] |

## 2. By error type

| Error type | N | Kept | Corrected | Dropped | 95% interval of dropped |
| --- | ---: | ---: | ---: | ---: | ---: |
| entity | 462 | 75.3 | 0.0 | 24.7 | [13.1, 36.9] |
| relation | 65 | 73.8 | 0.0 | 26.2 | [11.3, 37.0] |
| contradictory | 485 | 77.9 | 0.0 | 22.1 | [13.0, 28.0] |
| invented | 136 | 65.4 | 0.0 | 34.6 | [17.3, 57.4] |
| subjective | 21 | 33.3 | 0.0 | 66.7 | [41.2, 100.0] |
| unverifiable | 83 | 86.7 | 0.0 | 13.3 | [4.1, 25.0] |

## 3. By span length

| Span | N | Kept | Corrected | Dropped | 95% interval of dropped |
| --- | ---: | ---: | ---: | ---: | ---: |
| Detail (at most 3 content words) | 704 | 69.6 | 0.0 | 30.4 | [21.1, 38.5] |
| Statement | 548 | 82.5 | 0.0 | 17.5 | [10.8, 24.8] |

## 4. By generator

| Generator | N | Kept | Corrected | Dropped | 95% interval of dropped |
| --- | ---: | ---: | ---: | ---: | ---: |
| llama-3.1-8b-instruct | 399 | 82.5 | 0.0 | 17.5 | [4.7, 33.6] |
| qwen3-8b | 853 | 71.9 | 0.0 | 28.1 | [20.8, 35.3] |

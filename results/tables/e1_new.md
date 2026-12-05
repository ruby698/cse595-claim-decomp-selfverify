# E1: what the extractor did with the marked errors, new

1252 error spans in 67 responses, from 116 annotations. Shares are in percent. 10000 bootstrap resamples of the responses, seed 595.

## 1. All errors

| Unit | N | Kept | Corrected | Dropped | 95% interval of dropped |
| --- | ---: | ---: | ---: | ---: | ---: |
| Spans | 1252 | 75.7 | 0.0 | 24.3 | [17.1, 31.3] |
| Errors (overlapping spans merged) | 768 | 74.5 | 0.0 | 25.5 | [17.4, 32.9] |

## 2. By error type

| Error type | N | Kept | Corrected | Dropped | 95% interval of dropped |
| --- | ---: | ---: | ---: | ---: | ---: |
| entity | 462 | 75.5 | 0.0 | 24.5 | [12.9, 36.6] |
| relation | 65 | 73.8 | 0.0 | 26.2 | [11.3, 37.0] |
| contradictory | 485 | 79.0 | 0.0 | 21.0 | [12.1, 27.2] |
| invented | 136 | 65.4 | 0.0 | 34.6 | [17.3, 57.4] |
| subjective | 21 | 33.3 | 0.0 | 66.7 | [41.2, 100.0] |
| unverifiable | 83 | 86.7 | 0.0 | 13.3 | [4.1, 25.0] |

## 3. By span length

| Span | N | Kept | Corrected | Dropped | 95% interval of dropped |
| --- | ---: | ---: | ---: | ---: | ---: |
| Detail (at most 3 content words) | 704 | 70.5 | 0.0 | 29.5 | [20.4, 37.6] |
| Statement | 548 | 82.5 | 0.0 | 17.5 | [10.8, 24.8] |

## 4. By generator

| Generator | N | Kept | Corrected | Dropped | 95% interval of dropped |
| --- | ---: | ---: | ---: | ---: | ---: |
| llama-3.1-8b-instruct | 399 | 82.5 | 0.0 | 17.5 | [4.7, 33.6] |
| qwen3-8b | 853 | 72.6 | 0.0 | 27.4 | [20.1, 34.6] |

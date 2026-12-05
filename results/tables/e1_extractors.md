# E1: three extractors on our responses

1252 marked error spans in 67 responses to 35 prompts. Shares are in percent and differences in percentage points. 10000 bootstrap resamples of the prompts, seed 595.

## 1. What each extractor wrote

| Extractor | Responses of | Sentences | Without a claim | Claims | Claims per sentence | Words per claim | Answers not in the format |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| VeriScore | Llama | 660 | 23.0 | 1280 | 1.94 | 10.1 | n/a |
| VeriScore | Qwen | 756 | 25.7 | 1618 | 2.14 | 10.4 | n/a |
| Llama | Llama | 660 | 12.3 | 1643 | 2.49 | 10.1 | 5.8 |
| Llama | Qwen | 756 | 9.5 | 2523 | 3.34 | 10.4 | 15.1 |
| Qwen | Llama | 660 | 19.4 | 1001 | 1.52 | 10.9 | 0.0 |
| Qwen | Qwen | 756 | 15.5 | 1583 | 2.09 | 11.5 | 0.0 |

## 2. Marked errors that no claim states

| Extractor | Responses of |  | Error spans | Dropped | 95% interval |
| --- | --- | --- | ---: | ---: | ---: |
| VeriScore | both |  | 1252 | 24.3 | [15.9, 31.9] |
| VeriScore | Llama |  | 399 | 17.5 | [4.6, 33.3] |
| VeriScore | Qwen |  | 853 | 27.4 | [20.4, 34.6] |
| Llama | both |  | 1252 | 5.8 | [3.8, 7.8] |
| Llama | Llama | self | 399 | 7.5 | [3.0, 12.1] |
| Llama | Qwen | cross | 853 | 5.0 | [3.4, 7.2] |
| Qwen | both |  | 1252 | 10.0 | [6.8, 14.5] |
| Qwen | Llama | cross | 399 | 9.3 | [5.5, 13.3] |
| Qwen | Qwen | self | 853 | 10.3 | [6.2, 16.7] |

## 3. Differences

| Comparison | Difference in dropped share | 95% interval |
| --- | ---: | ---: |
| Llama as extractor minus VeriScore's extractor, all spans | -18.5 | [-25.0, -11.1] |
| Qwen as extractor minus VeriScore's extractor, all spans | -14.3 | [-20.5, -6.9] |
| Llama on its own responses minus VeriScore's extractor on them | -10.0 | [-22.0, +0.0] |
| Qwen on its own responses minus VeriScore's extractor on them | -17.1 | [-23.0, -10.2] |
| Self minus cross: mean of the two own-response cells minus mean of the two other-response cells | +1.8 | [-1.6, +4.8] |
| Llama as extractor minus Qwen as extractor, all spans | -4.2 | [-8.4, -1.0] |

## 4. Dropped, by type of error and by length of the span

A span is a detail if it has at most 3 content words (a name, a number, a date) and a statement otherwise.

| Spans | Error spans | Dropped, VeriScore | Dropped, Llama | Dropped, Qwen |
| --- | ---: | ---: | ---: | ---: |
| entity | 462 | 24.5 | 4.3 | 7.6 |
| relation | 65 | 26.2 | 13.8 | 20.0 |
| contradictory | 485 | 21.0 | 4.3 | 8.9 |
| invented | 136 | 34.6 | 11.8 | 12.5 |
| subjective | 21 | 66.7 | 33.3 | 47.6 |
| unverifiable | 83 | 13.3 | 0.0 | 8.4 |
| detail | 704 | 29.5 | 6.5 | 9.5 |
| statement | 548 | 17.5 | 4.9 | 10.6 |

## 5. Overlap

| Spans | Count | Share of all spans |
| --- | ---: | ---: |
| Dropped by all three extractors | 22 | 1.8 |
| Dropped by VeriScore's extractor only | 193 | 15.4 |
| Dropped by VeriScore's extractor and kept by at least one generator | 282 | 22.5 |
| Kept by VeriScore's extractor and dropped by at least one generator | 61 | 4.9 |
| Kept by all three extractors | 887 | 70.8 |

## 6. Dropped, by the word rules alone

Without the pairs that were decided by reading. Strict: a span is kept only if the rules accept a claim. Lenient: also if they raise a claim for review.

| Extractor | Dropped, strict rule | Dropped, as reviewed (table 2) | Dropped, lenient rule |
| --- | ---: | ---: | ---: |
| VeriScore | 37.4 | 24.3 | 15.9 |
| Llama | 16.3 | 5.8 | 3.9 |
| Qwen | 21.4 | 10.0 | 7.4 |

# Error analysis: which errors are lost

1252 marked error spans and 2898 claims of VeriScore's extractor, 863 of them false, in 70 responses to 35 prompts. Shares are in percent. 10000 bootstrap resamples of the prompts, seed 595.

## 1. Extraction: dropped errors by the shape of the sentence

A sentence is what spaCy returned to the extractor. A Markdown block often comes back as one sentence of several lines.

| The error stands in a sentence of | Error spans | Dropped, VeriScore | Dropped, Llama | Dropped, Qwen |
| --- | ---: | ---: | ---: | ---: |
| 1 line | 437 | 7.1 [3.2, 12.3] | 4.8 [1.7, 9.2] | 7.6 [5.2, 10.0] |
| 2 or 3 lines | 182 | 18.1 [9.3, 28.8] | 8.8 [2.8, 15.5] | 12.6 [5.4, 21.6] |
| 4 or more lines | 633 | 37.9 [27.3, 45.4] | 5.7 [2.6, 7.8] | 10.9 [4.9, 19.4] |
| all | 1252 | 24.3 [15.9, 31.9] | 5.8 [3.8, 7.8] | 10.0 [6.8, 14.5] |

Of the 304 spans that VeriScore's extractor drops:

| The error stands in a sentence of | Dropped spans | Share of the dropped spans | Of these, in a sentence without any claim |
| --- | ---: | ---: | ---: |
| 1 line | 31 | 10.2 | 16 |
| 2 or 3 lines | 33 | 10.9 | 6 |
| 4 or more lines | 240 | 78.9 | 14 |
| all | 304 | 100.0 | 36 |

## 2. Extraction: dropped errors by the layout of the line

| The error stands in a | Error spans | Dropped, VeriScore | Dropped, Llama | Dropped, Qwen |
| --- | ---: | ---: | ---: | ---: |
| paragraph | 427 | 11.5 [7.1, 18.7] | 6.1 [3.2, 10.1] | 11.0 [8.1, 15.3] |
| list item | 706 | 32.3 [19.7, 41.6] | 6.1 [3.0, 8.6] | 10.1 [4.7, 16.7] |
| table row | 81 | 22.2 [8.8, 32.6] | 3.7 [0.0, 7.7] | 1.2 [0.0, 3.5] |
| heading | 38 | 23.7 [9.1, 51.6] | 2.6 [0.0, 6.4] | 15.8 [8.0, 25.0] |

By the generator of the response, VeriScore's extractor:

| Responses of | Error spans | In a sentence of one line | Dropped there | In a sentence of several lines | Dropped there |
| --- | ---: | ---: | ---: | ---: | ---: |
| Llama | 399 | 59.6 | 4.2 | 40.4 | 37.3 |
| Qwen | 853 | 23.3 | 10.6 | 76.7 | 32.6 |

## 3. Extraction: what each extractor wrote, by the shape of the sentence

| Extractor | Sentence of | Sentences | Words | Without a claim | Claims | Claims per 100 words |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| VeriScore | 1 line | 892 | 14228 | 22.4 | 1713 | 12.0 |
| VeriScore | 2 or 3 lines | 360 | 6451 | 36.9 | 669 | 10.4 |
| VeriScore | 4 or more lines | 164 | 8541 | 7.9 | 770 | 9.0 |
| Llama | 1 line | 892 | 14228 | 12.7 | 2075 | 14.6 |
| Llama | 2 or 3 lines | 360 | 6451 | 10.8 | 1392 | 21.6 |
| Llama | 4 or more lines | 164 | 8541 | 0.6 | 1312 | 15.4 |
| Qwen | 1 line | 892 | 14228 | 15.5 | 1382 | 9.7 |
| Qwen | 2 or 3 lines | 360 | 6451 | 28.1 | 536 | 8.3 |
| Qwen | 4 or more lines | 164 | 8541 | 3.7 | 767 | 9.0 |

## 4. Verification: by how many verifiers a false claim is called true

| Verifiers | By 0 | By 1 | By 2 | By 3 | By 4 | By 5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All five | 18.8 | 16.2 | 17.6 | 14.1 | 17.5 | 15.8 |
| The three with evidence | 37.8 | 14.6 | 25.1 | 22.5 |  |  |
| The two generators, no evidence | 29.1 | 31.5 | 39.4 |  |  |  |
| The two generators, evidence | 41.6 | 13.3 | 45.1 |  |  |  |

## 5. Verification: do the verifiers miss the same false claims

Of the false claims that the verifier of the row calls true, the share that the verifier of the column also calls true.

|  | Misses | Llama, no evidence | Qwen, no evidence | Llama, evidence | Qwen, evidence | VeriScore verifier, evidence |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Llama, no evidence | 396 |  | 85.9 | 69.9 | 73.2 | 44.9 |
| Qwen, no evidence | 556 | 61.2 |  | 59.5 | 66.2 | 36.2 |
| Llama, evidence | 426 | 65.0 | 77.7 |  | 91.3 | 47.7 |
| Qwen, evidence | 467 | 62.1 | 78.8 | 83.3 |  | 44.3 |
| VeriScore verifier, evidence | 249 | 71.5 | 80.7 | 81.5 | 83.1 |  |

## 6. Verification: miss rate by the length of the marked error

A detail is a span of at most 3 content words. A claim can state errors of both kinds.

| The claim states | False claims | Llama, no evidence | Qwen, no evidence | Llama, evidence | Qwen, evidence | VeriScore verifier, evidence |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| details only | 259 | 47.5 [38.3, 54.9] | 66.0 [58.5, 74.7] | 47.1 [38.1, 55.1] | 51.4 [42.3, 61.0] | 37.5 [28.2, 46.2] |
| statements only | 444 | 50.0 [41.3, 58.6] | 70.0 [63.5, 76.0] | 57.9 [51.4, 64.4] | 64.4 [58.8, 70.2] | 27.0 [19.7, 35.9] |
| both | 160 | 31.9 [22.4, 38.2] | 46.2 [34.2, 60.5] | 29.4 [18.5, 38.5] | 30.0 [21.3, 39.7] | 20.0 [10.7, 28.1] |

## 7. Verification: miss rate by whether the search results repeat the wrong detail

246 false claims state a short `entity` error. The verifiers without evidence do not read the search results; their rows show how hard the two groups of claims are without them.

| Verifier | Miss rate, results repeat the wrong detail (160 claims) | Miss rate, results do not repeat it (86 claims) | Difference | 95% interval |
| --- | ---: | ---: | ---: | ---: |
| Llama, no evidence | 47.5 | 32.6 | +14.9 | [-2.1, +28.7] |
| Qwen, no evidence | 61.9 | 57.0 | +4.9 | [-13.2, +20.3] |
| Llama, evidence | 47.5 | 17.4 | +30.1 | [+14.0, +42.7] |
| Qwen, evidence | 50.0 | 22.1 | +27.9 | [+12.4, +40.3] |
| VeriScore verifier, evidence | 41.9 | 12.8 | +29.1 | [+11.3, +42.5] |

Change in the miss rate from no evidence to evidence, for the same verifier:

| Verifier | Results repeat the wrong detail | Results do not repeat it | Difference | 95% interval |
| --- | ---: | ---: | ---: | ---: |
| Llama | +0.0 [-12.1, +11.0] | -15.1 [-24.7, -7.0] | +15.1 | [+2.1, +28.5] |
| Qwen | -11.9 [-23.8, -0.6] | -34.9 [-50.6, -19.7] | +23.0 | [+7.2, +40.1] |

## 8. Both stages: by how many verifiers a marked error is caught

A marked error is caught by a verifier if the verifier calls at least one of the claims that state it false.

| Responses of | Error spans | Lost in extraction | Stated in a claim, caught by no verifier | Caught by one to four | Caught by all five | Caught by at least one | Caught by at least one with evidence |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| both | 1252 | 24.3 | 5.0 | 44.9 | 25.8 | 70.7 [63.5, 78.4] | 68.1 [60.6, 76.4] |
| Llama | 399 | 17.5 | 6.0 | 53.4 | 23.1 | 76.4 [60.3, 90.3] | 72.7 [56.7, 86.0] |
| Qwen | 853 | 27.4 | 4.6 | 40.9 | 27.1 | 68.0 [60.7, 74.8] | 66.0 [58.3, 73.3] |

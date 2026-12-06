# E3 with three extractors

1252 marked error spans in 70 responses to 35 prompts. Shares are in percent and differences in percentage points. 10000 bootstrap resamples and 10000 permutations of the prompts, seed 595.

## 1. What becomes of a marked error

| Extractor | Verifier | Claims | Lost in extraction | Missed in verification | Caught | 95% interval of caught | Caught, Llama's responses | Caught, Qwen's responses |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| VeriScore | Llama, no evidence | 2898 | 24.3 | 24.6 | 51.1 | [44.3, 58.9] | 53.4 | 50.1 |
| VeriScore | Qwen, no evidence | 2898 | 24.3 | 39.4 | 36.3 | [31.0, 42.1] | 37.3 | 35.9 |
| VeriScore | Llama, evidence | 2898 | 24.3 | 21.3 | 54.4 | [46.8, 62.4] | 57.1 | 53.1 |
| VeriScore | Qwen, evidence | 2898 | 24.3 | 24.4 | 51.4 | [43.9, 58.7] | 54.4 | 49.9 |
| VeriScore | VeriScore verifier, evidence | 2898 | 24.3 | 12.9 | 62.8 | [54.1, 72.1] | 66.7 | 61.0 |
| Llama | Llama, no evidence | 4166 | 5.8 | 26.5 | 67.7 | [62.3, 72.4] | 61.7 | 70.5 |
| Llama | Qwen, no evidence | 4166 | 5.8 | 47.0 | 47.1 | [39.7, 52.9] | 45.9 | 47.7 |
| Qwen | Llama, no evidence | 2584 | 10.0 | 30.7 | 59.3 | [51.3, 66.5] | 50.4 | 63.5 |
| Qwen | Qwen, no evidence | 2584 | 10.0 | 50.6 | 39.5 | [32.3, 46.0] | 36.6 | 40.8 |
| Qwen | Llama, evidence | 2584 | 10.0 | 25.1 | 64.9 | [55.7, 71.6] | 59.6 | 67.4 |
| Qwen | Qwen, evidence | 2584 | 10.0 | 29.9 | 60.1 | [52.7, 66.3] | 52.6 | 63.7 |

## 2. A generator as the extractor minus VeriScore's extractor

For the same verifier and the same marked errors.

| Extractor | Verifier | Lost in extraction | Missed in verification | Caught | 95% interval of caught |
| --- | --- | ---: | ---: | ---: | ---: |
| Llama | Llama, no evidence | -18.5 | +1.9 | +16.5 | [+9.1, +22.9] |
| Llama | Qwen, no evidence | -18.5 | +7.7 | +10.8 | [+5.1, +15.9] |
| Qwen | Llama, no evidence | -14.3 | +6.1 | +8.2 | [+0.7, +14.9] |
| Qwen | Qwen, no evidence | -14.3 | +11.2 | +3.1 | [-1.9, +7.1] |
| Qwen | Llama, evidence | -14.3 | +3.8 | +10.5 | [+1.2, +18.2] |
| Qwen | Qwen, evidence | -14.3 | +5.5 | +8.8 | [+2.2, +14.2] |

## 3. The verifiers on each extractor's claims

| Extractor | Verifier | False claims | True claims | Miss rate | 95% interval | False-alarm rate | 95% interval |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| VeriScore | Llama, no evidence | 863 | 2035 | 45.9 | [39.5, 52.0] | 18.7 | [13.5, 24.8] |
| VeriScore | Qwen, no evidence | 863 | 2035 | 64.4 | [59.1, 70.0] | 9.6 | [6.7, 13.4] |
| VeriScore | Llama, evidence | 863 | 2035 | 49.4 | [43.5, 55.5] | 8.6 | [5.6, 12.8] |
| VeriScore | Qwen, evidence | 863 | 2035 | 54.1 | [48.4, 60.4] | 6.2 | [3.4, 10.2] |
| VeriScore | VeriScore verifier, evidence | 863 | 2035 | 28.9 | [22.7, 35.1] | 23.0 | [17.6, 29.1] |
| Llama | Llama, no evidence | 1284 | 2882 | 40.3 | [34.7, 47.1] | 23.6 | [18.1, 29.9] |
| Llama | Qwen, no evidence | 1284 | 2882 | 64.1 | [58.2, 70.9] | 12.2 | [8.3, 17.0] |
| Qwen | Llama, no evidence | 845 | 1739 | 44.0 | [37.2, 51.1] | 18.9 | [14.1, 24.3] |
| Qwen | Qwen, no evidence | 845 | 1739 | 63.7 | [57.5, 70.8] | 9.3 | [7.1, 11.8] |
| Qwen | Llama, evidence | 845 | 1739 | 42.4 | [36.8, 49.4] | 9.2 | [6.9, 11.9] |
| Qwen | Qwen, evidence | 845 | 1739 | 48.3 | [42.9, 55.1] | 4.7 | [3.5, 6.0] |

Self minus cross in the miss rate: the mean of the two cells in which a model verifies claims from its own responses minus the mean of the two other cells. The rows of VeriScore's extractor repeat e2_stats.md; their intervals and p-values can differ from it in the last digit, because the resamples are drawn separately.

| Extractor | Condition | Self minus cross | 95% interval | p |
| --- | --- | ---: | ---: | ---: |
| VeriScore | no evidence | -1.2 | [-6.8, +5.3] | 0.7322 |
| VeriScore | evidence | -0.7 | [-3.8, +2.9] | 0.7149 |
| Llama | no evidence | +4.3 | [+0.4, +7.8] | 0.0500 |
| Qwen | no evidence | +2.5 | [-1.0, +6.9] | 0.2794 |
| Qwen | evidence | -1.4 | [-3.6, +0.9] | 0.2495 |

## 4. One model in every role, no evidence

| Responses of | Extractor | Verifier | Roles of the generator | Lost in extraction | Missed in verification | Caught | 95% interval of caught |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: |
| Llama | Llama | Llama | extractor and verifier | 7.5 | 30.8 | 61.7 | [55.4, 69.8] |
| Llama | Llama | Qwen | extractor | 7.5 | 46.6 | 45.9 | [38.8, 53.6] |
| Llama | Qwen | Llama | verifier | 9.3 | 40.4 | 50.4 | [42.9, 60.5] |
| Llama | Qwen | Qwen | neither | 9.3 | 54.1 | 36.6 | [30.1, 45.9] |
| Qwen | Llama | Llama | neither | 5.0 | 24.5 | 70.5 | [63.7, 75.2] |
| Qwen | Llama | Qwen | verifier | 5.0 | 47.2 | 47.7 | [38.7, 54.1] |
| Qwen | Qwen | Llama | extractor | 10.3 | 26.1 | 63.5 | [53.9, 70.6] |
| Qwen | Qwen | Qwen | extractor and verifier | 10.3 | 48.9 | 40.8 | [31.4, 48.1] |

Differences in the share of marked errors caught. Each is a mean over the two generators and over the role that is not named, so it does not depend on which model extracts or verifies better overall.

| Contrast | Difference in caught | 95% interval | p |
| --- | ---: | ---: | ---: |
| The extractor is the generator, minus the extractor is the other model | +1.7 | [-1.6, +4.7] | 0.2918 |
| The verifier is the generator, minus the verifier is the other model | -4.0 | [-7.6, +0.0] | 0.0457 |
| The generator in both roles, minus the other model in both roles | -2.3 | [-7.4, +2.8] | 0.3811 |

## 5. The factuality score

The share of a generator's claims that the annotation calls true, and that the verifier calls true. The gap is the score of Llama's claims minus the score of Qwen's.

| Extractor | Verifier | Annotated true, Llama / Qwen | Called true, Llama / Qwen | Reported minus annotated, Llama / Qwen | Annotated gap | Reported gap | 95% interval of the reported gap | Reported gap minus annotated gap | 95% interval |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| VeriScore | Llama, no evidence | 75.1 / 66.4 | 72.6 / 69.3 | -2.5 / +3.0 | +8.7 | +3.2 | [-2.4, +8.6] | -5.5 | [-11.5, +0.8] |
| VeriScore | Qwen, no evidence | 75.1 / 66.4 | 83.8 / 81.8 | +8.7 / +15.5 | +8.7 | +1.9 | [-4.1, +8.3] | -6.8 | [-13.1, -0.4] |
| VeriScore | Llama, evidence | 75.1 / 66.4 | 82.7 / 75.8 | +7.6 / +9.5 | +8.7 | +6.8 | [+1.7, +12.0] | -1.9 | [-6.6, +2.7] |
| VeriScore | Qwen, evidence | 75.1 / 66.4 | 85.1 / 79.5 | +10.0 / +13.2 | +8.7 | +5.5 | [-0.1, +11.0] | -3.2 | [-8.8, +2.3] |
| VeriScore | VeriScore verifier, evidence | 75.1 / 66.4 | 67.5 / 58.8 | -7.6 / -7.5 | +8.7 | +8.7 | [+2.4, +15.3] | -0.0 | [-5.4, +5.7] |
| Llama | Llama, no evidence | 72.2 / 67.2 | 66.7 / 64.3 | -5.5 / -2.9 | +5.1 | +2.4 | [-5.0, +8.3] | -2.7 | [-9.7, +3.8] |
| Llama | Qwen, no evidence | 72.2 / 67.2 | 79.2 / 81.3 | +6.9 / +14.1 | +5.1 | -2.1 | [-7.8, +3.2] | -7.2 | [-13.5, -0.3] |
| Qwen | Llama, no evidence | 71.8 / 64.4 | 71.5 / 67.4 | -0.3 / +3.0 | +7.4 | +4.1 | [-2.0, +9.8] | -3.3 | [-9.2, +2.9] |
| Qwen | Qwen, no evidence | 71.8 / 64.4 | 82.2 / 81.6 | +10.4 / +17.2 | +7.4 | +0.6 | [-4.8, +6.0] | -6.8 | [-12.7, -0.8] |
| Qwen | Llama, evidence | 71.8 / 64.4 | 79.8 / 71.9 | +8.0 / +7.5 | +7.4 | +7.9 | [+1.6, +14.4] | +0.5 | [-3.9, +5.3] |
| Qwen | Qwen, evidence | 71.8 / 64.4 | 84.9 / 76.8 | +13.1 / +12.4 | +7.4 | +8.1 | [+2.5, +13.9] | +0.7 | [-4.3, +6.3] |

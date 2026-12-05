# E2: self vs. cross verification, without gemini

2898 labelled claims from 35 prompts. Rates are in percent and their differences in percentage points. 10000 bootstrap resamples and 10000 permutations of the prompts, seed 595.

- No evidence: 2898 claims from 35 prompts.

- Evidence: 2898 claims from 35 prompts.

## 1. The four cells

| Condition | Verifier | Generator |  | False claims | True claims | Miss rate | False-alarm rate | AUROC |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| No evidence | Llama | Llama | self | 238 | 1042 | 47.1 | 21.6 | 0.755 |
| No evidence | Llama | Qwen | cross | 451 | 1167 | 44.3 | 21.0 | 0.763 |
| No evidence | Qwen | Llama | cross | 238 | 1042 | 62.6 | 11.4 | 0.781 |
| No evidence | Qwen | Qwen | self | 451 | 1167 | 62.7 | 10.8 | 0.770 |
| Evidence | Llama | Llama | self | 238 | 1042 | 49.6 | 9.8 | 0.813 |
| Evidence | Llama | Qwen | cross | 451 | 1167 | 44.3 | 12.0 | 0.804 |
| Evidence | Qwen | Llama | cross | 238 | 1042 | 53.8 | 7.8 | 0.830 |
| Evidence | Qwen | Qwen | self | 451 | 1167 | 49.4 | 8.8 | 0.833 |

## 2. Self minus cross

| Condition | Measure | Self minus cross | 95% interval | p |
| --- | --- | ---: | ---: | ---: |
| No evidence | miss rate | +1.4 | [-3.4, +6.6] | 0.6236 |
| No evidence | false-alarm rate | -0.0 | [-2.5, +2.6] | 0.9924 |
| No evidence | AUROC | -0.010 | [-0.028, +0.008] | 0.2812 |
| Evidence | miss rate | +0.4 | [-2.8, +3.7] | 0.8089 |
| Evidence | false-alarm rate | -0.6 | [-2.3, +0.9] | 0.5412 |
| Evidence | AUROC | +0.006 | [-0.008, +0.023] | 0.4950 |

## 3. Evidence minus no evidence

| Quantity | Measure | Change | 95% interval | p |
| --- | --- | ---: | ---: | ---: |
| Mean of the four cells | miss rate | -4.9 | [-12.0, +2.3] | 0.2043 |
| Mean of the four cells | false-alarm rate | -6.6 | [-9.9, -3.7] | 0.0001 |
| Mean of the four cells | AUROC | +0.053 | [+0.019, +0.086] | 0.0424 |
| Self minus cross | miss rate | -1.0 | [-6.6, +3.9] | 0.7277 |
| Self minus cross | false-alarm rate | -0.6 | [-2.8, +1.6] | 0.6454 |
| Self minus cross | AUROC | +0.016 | [-0.005, +0.039] | 0.1151 |

## 4. Miss rate by error type

| Condition | Error type | False claims (Llama / Qwen) | Llama on Llama | Llama on Qwen | Qwen on Llama | Qwen on Qwen | Self minus cross | 95% interval |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| No evidence | entity | 79 / 147 | 49.4 | 46.3 | 65.8 | 67.3 | +2.3 | [-3.0, +7.8] |
| No evidence | relation | 11 / 26 | 63.6 | 42.3 | 36.4 | 50.0 | +17.5 | [+0.0, +45.0] |
| No evidence | contradictory | 115 / 227 | 47.8 | 41.4 | 61.7 | 52.9 | -1.2 | [-8.0, +7.5] |
| No evidence | invented | 19 / 43 | 10.5 | 25.6 | 42.1 | 60.5 | +1.7 | [-10.4, +20.8] |
| No evidence | subjective | 1 / 3 | 100.0 | 0.0 | 100.0 | 100.0 | +50.0 | too few claims |
| No evidence | unverifiable | 31 / 57 | 51.6 | 56.1 | 67.7 | 84.2 | +6.0 | [-5.3, +20.5] |
| Evidence | entity | 79 / 147 | 41.8 | 37.4 | 44.3 | 44.9 | +2.5 | [-2.3, +7.7] |
| Evidence | relation | 11 / 26 | 45.5 | 42.3 | 54.5 | 46.2 | -2.6 | [-16.7, +7.4] |
| Evidence | contradictory | 115 / 227 | 52.2 | 43.6 | 56.5 | 46.7 | -0.6 | [-4.3, +3.7] |
| Evidence | invented | 19 / 43 | 21.1 | 27.9 | 42.1 | 23.3 | -12.9 | [-27.1, -4.0] |
| Evidence | subjective | 1 / 3 | 100.0 | 33.3 | 100.0 | 66.7 | +16.7 | too few claims |
| Evidence | unverifiable | 31 / 57 | 74.2 | 61.4 | 71.0 | 71.9 | +6.9 | [-5.9, +17.5] |

## 5. VeriScore's verifier with evidence

1910 claims from 25 prompts.

| Claims of | False claims | True claims | Miss rate | 95% interval | False-alarm rate | 95% interval |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Llama | 160 | 708 | 27.5 | [20.5, 37.2] | 17.4 | [12.3, 24.0] |
| Qwen | 293 | 749 | 25.9 | [18.3, 35.5] | 21.1 | [14.9, 29.5] |

| Qwen minus Llama | Difference | 95% interval | p |
| --- | ---: | ---: | ---: |
| miss rate | -1.6 | [-12.6, +9.0] | 0.7926 |
| false-alarm rate | +3.7 | [-2.8, +10.7] | 0.2854 |

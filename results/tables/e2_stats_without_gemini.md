# E2: self vs. cross verification, without gemini

2898 labelled claims from 35 prompts. Rates are in percent and their differences in percentage points. 10000 bootstrap resamples and 10000 permutations of the prompts, seed 595.

- No evidence: 2898 claims from 35 prompts.

- Evidence: 1910 claims from 25 prompts.

## 1. The four cells

| Condition | Verifier | Generator |  | False claims | True claims | Miss rate | False-alarm rate | AUROC |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| No evidence | Llama | Llama | self | 238 | 1042 | 47.1 | 21.6 | 0.755 |
| No evidence | Llama | Qwen | cross | 451 | 1167 | 44.3 | 21.0 | 0.763 |
| No evidence | Qwen | Llama | cross | 238 | 1042 | 62.6 | 11.4 | 0.781 |
| No evidence | Qwen | Qwen | self | 451 | 1167 | 62.7 | 10.8 | 0.770 |
| Evidence | Llama | Llama | self | 160 | 708 | 51.9 | 6.4 | 0.858 |
| Evidence | Llama | Qwen | cross | 293 | 749 | 44.0 | 6.0 | 0.844 |
| Evidence | Qwen | Llama | cross | 160 | 708 | 54.4 | 4.0 | 0.872 |
| Evidence | Qwen | Qwen | self | 293 | 749 | 52.9 | 4.1 | 0.873 |

## 2. Self minus cross

| Condition | Measure | Self minus cross | 95% interval | p |
| --- | --- | ---: | ---: | ---: |
| No evidence | miss rate | +1.4 | [-3.5, +6.7] | 0.6176 |
| No evidence | false-alarm rate | -0.0 | [-2.6, +2.6] | 0.9943 |
| No evidence | AUROC | -0.010 | [-0.028, +0.008] | 0.2770 |
| Evidence | miss rate | +3.2 | [-0.6, +6.9] | 0.2090 |
| Evidence | false-alarm rate | +0.3 | [-1.1, +1.6] | 0.6943 |
| Evidence | AUROC | +0.008 | [-0.012, +0.033] | 0.5548 |

## 3. Evidence minus no evidence

| Quantity | Measure | Change | 95% interval | p |
| --- | --- | ---: | ---: | ---: |
| Mean of the four cells | miss rate | -2.5 | [-12.4, +6.5] | 0.6444 |
| Mean of the four cells | false-alarm rate | -6.1 | [-9.4, -3.8] | 0.0001 |
| Mean of the four cells | AUROC | +0.046 | [+0.004, +0.090] | 0.1730 |
| Self minus cross | miss rate | -2.5 | [-9.0, +3.6] | 0.4985 |
| Self minus cross | false-alarm rate | -0.4 | [-3.0, +2.0] | 0.7552 |
| Self minus cross | AUROC | +0.032 | [+0.005, +0.061] | 0.0185 |

## 4. Miss rate by error type

| Condition | Error type | False claims (Llama / Qwen) | Llama on Llama | Llama on Qwen | Qwen on Llama | Qwen on Qwen | Self minus cross | 95% interval |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| No evidence | entity | 79 / 147 | 49.4 | 46.3 | 65.8 | 67.3 | +2.3 | [-2.9, +8.0] |
| No evidence | relation | 11 / 26 | 63.6 | 42.3 | 36.4 | 50.0 | +17.5 | [+0.0, +45.4] |
| No evidence | contradictory | 115 / 227 | 47.8 | 41.4 | 61.7 | 52.9 | -1.2 | [-8.1, +7.5] |
| No evidence | invented | 19 / 43 | 10.5 | 25.6 | 42.1 | 60.5 | +1.7 | [-10.1, +19.1] |
| No evidence | subjective | 1 / 3 | 100.0 | 0.0 | 100.0 | 100.0 | +50.0 | too few claims |
| No evidence | unverifiable | 31 / 57 | 51.6 | 56.1 | 67.7 | 84.2 | +6.0 | [-5.0, +20.5] |
| Evidence | entity | 64 / 131 | 43.8 | 38.9 | 46.9 | 46.6 | +2.3 | [-3.9, +8.5] |
| Evidence | relation | 11 / 19 | 45.5 | 42.1 | 54.5 | 52.6 | +0.7 | [-12.5, +10.6] |
| Evidence | contradictory | 58 / 98 | 53.4 | 38.8 | 55.2 | 48.0 | +3.7 | [-2.4, +9.4] |
| Evidence | invented | 16 / 39 | 25.0 | 28.2 | 43.8 | 25.6 | -10.7 | [-21.4, -1.8] |
| Evidence | subjective | 1 / 3 | 100.0 | 33.3 | 100.0 | 66.7 | +16.7 | too few claims |
| Evidence | unverifiable | 28 / 51 | 78.6 | 62.7 | 71.4 | 74.5 | +9.5 | [-1.4, +21.5] |

## 5. VeriScore's verifier with evidence

1910 claims from 25 prompts.

| Claims of | False claims | True claims | Miss rate | 95% interval | False-alarm rate | 95% interval |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Llama | 160 | 708 | 27.5 | [20.6, 37.3] | 17.4 | [12.4, 24.1] |
| Qwen | 293 | 749 | 25.9 | [18.2, 35.4] | 21.1 | [14.9, 29.4] |

| Qwen minus Llama | Difference | 95% interval | p |
| --- | ---: | ---: | ---: |
| miss rate | -1.6 | [-12.4, +9.3] | 0.7958 |
| false-alarm rate | +3.7 | [-2.8, +10.7] | 0.2819 |

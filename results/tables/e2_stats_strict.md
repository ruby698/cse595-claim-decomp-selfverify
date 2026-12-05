# E2: self vs. cross verification, strict labels

2823 labelled claims from 35 prompts. Rates are in percent and their differences in percentage points. 10000 bootstrap resamples and 10000 permutations of the prompts, seed 595.

- No evidence: 2823 claims from 35 prompts.

- Evidence: 1843 claims from 25 prompts.

## 1. The four cells

| Condition | Verifier | Generator |  | False claims | True claims | Miss rate | False-alarm rate | AUROC |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| No evidence | Llama | Llama | self | 294 | 961 | 45.2 | 18.5 | 0.785 |
| No evidence | Llama | Qwen | cross | 493 | 1075 | 45.2 | 18.9 | 0.778 |
| No evidence | Qwen | Llama | cross | 294 | 961 | 64.6 | 10.3 | 0.785 |
| No evidence | Qwen | Qwen | self | 493 | 1075 | 61.3 | 8.9 | 0.780 |
| Evidence | Llama | Llama | self | 146 | 699 | 48.6 | 6.2 | 0.869 |
| Evidence | Llama | Qwen | cross | 249 | 749 | 40.2 | 6.0 | 0.849 |
| Evidence | Qwen | Llama | cross | 146 | 699 | 52.7 | 3.7 | 0.872 |
| Evidence | Qwen | Qwen | self | 249 | 749 | 47.8 | 4.1 | 0.885 |

## 2. Self minus cross

| Condition | Measure | Self minus cross | 95% interval | p |
| --- | --- | ---: | ---: | ---: |
| No evidence | miss rate | -1.7 | [-7.6, +5.9] | 0.6418 |
| No evidence | false-alarm rate | -0.9 | [-3.1, +1.2] | 0.4503 |
| No evidence | AUROC | +0.001 | [-0.017, +0.018] | 0.8598 |
| Evidence | miss rate | +1.8 | [-2.5, +6.5] | 0.5258 |
| Evidence | false-alarm rate | +0.3 | [-1.1, +1.7] | 0.6792 |
| Evidence | AUROC | +0.017 | [-0.004, +0.042] | 0.2051 |

## 3. Evidence minus no evidence

| Quantity | Measure | Change | 95% interval | p |
| --- | --- | ---: | ---: | ---: |
| Mean of the four cells | miss rate | -3.5 | [-14.0, +5.7] | 0.5676 |
| Mean of the four cells | false-alarm rate | -6.0 | [-9.3, -3.6] | 0.0001 |
| Mean of the four cells | AUROC | +0.043 | [-0.004, +0.089] | 0.2559 |
| Self minus cross | miss rate | -2.8 | [-10.7, +4.0] | 0.4831 |
| Self minus cross | false-alarm rate | +0.0 | [-2.3, +2.3] | 0.9751 |
| Self minus cross | AUROC | +0.036 | [+0.012, +0.065] | 0.0033 |

## 4. Miss rate by error type

| Condition | Error type | False claims (Llama / Qwen) | Llama on Llama | Llama on Qwen | Qwen on Llama | Qwen on Qwen | Self minus cross | 95% interval |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| No evidence | entity | 102 / 195 | 49.0 | 44.1 | 65.7 | 62.1 | +0.6 | [-4.2, +6.2] |
| No evidence | relation | 25 / 28 | 28.0 | 46.4 | 52.0 | 53.6 | -8.4 | [-26.4, +36.5] |
| No evidence | contradictory | 158 / 308 | 52.5 | 44.8 | 66.5 | 56.8 | -1.0 | [-6.5, +7.6] |
| No evidence | invented | 45 / 43 | 22.2 | 25.6 | 66.7 | 60.5 | -4.8 | [-14.0, +8.9] |
| No evidence | subjective | 0 / 1 | n/a | 0.0 | n/a | 100.0 | n/a | too few claims |
| No evidence | unverifiable | 7 / 15 | 57.1 | 40.0 | 28.6 | 73.3 | +31.0 | too few claims |
| Evidence | entity | 64 / 131 | 43.8 | 38.9 | 46.9 | 46.6 | +2.3 | [-3.9, +8.5] |
| Evidence | relation | 11 / 19 | 45.5 | 42.1 | 54.5 | 52.6 | +0.7 | [-12.5, +10.6] |
| Evidence | contradictory | 62 / 100 | 54.8 | 38.0 | 58.1 | 47.0 | +2.9 | [-3.3, +9.1] |
| Evidence | invented | 30 / 39 | 50.0 | 28.2 | 60.0 | 25.6 | -6.3 | [-18.8, +0.6] |
| Evidence | subjective | 0 / 1 | n/a | 0.0 | n/a | 0.0 | n/a | too few claims |
| Evidence | unverifiable | 6 / 9 | 66.7 | 44.4 | 66.7 | 44.4 | +0.0 | too few claims |

## 5. VeriScore's verifier with evidence

1843 claims from 25 prompts.

| Claims of | False claims | True claims | Miss rate | 95% interval | False-alarm rate | 95% interval |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Llama | 146 | 699 | 27.4 | [20.0, 38.0] | 16.3 | [11.6, 22.5] |
| Qwen | 249 | 749 | 26.9 | [18.6, 36.7] | 21.1 | [14.9, 29.4] |

| Qwen minus Llama | Difference | 95% interval | p |
| --- | ---: | ---: | ---: |
| miss rate | -0.5 | [-11.9, +9.8] | 0.9356 |
| false-alarm rate | +4.8 | [-1.5, +11.8] | 0.1540 |

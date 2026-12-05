# E2: self vs. cross verification, strict labels

2823 labelled claims from 35 prompts. Rates are in percent and their differences in percentage points. 10000 bootstrap resamples and 10000 permutations of the prompts, seed 595.

- No evidence: 2823 claims from 35 prompts.

- Evidence: 2823 claims from 35 prompts.

## 1. The four cells

| Condition | Verifier | Generator |  | False claims | True claims | Miss rate | False-alarm rate | AUROC |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| No evidence | Llama | Llama | self | 294 | 961 | 45.2 | 18.5 | 0.785 |
| No evidence | Llama | Qwen | cross | 493 | 1075 | 45.2 | 18.9 | 0.778 |
| No evidence | Qwen | Llama | cross | 294 | 961 | 64.6 | 10.3 | 0.785 |
| No evidence | Qwen | Qwen | self | 493 | 1075 | 61.3 | 8.9 | 0.780 |
| Evidence | Llama | Llama | self | 294 | 961 | 51.4 | 7.7 | 0.820 |
| Evidence | Llama | Qwen | cross | 493 | 1075 | 45.8 | 9.6 | 0.818 |
| Evidence | Qwen | Llama | cross | 294 | 961 | 57.8 | 6.3 | 0.826 |
| Evidence | Qwen | Qwen | self | 493 | 1075 | 48.9 | 6.1 | 0.854 |

## 2. Self minus cross

| Condition | Measure | Self minus cross | 95% interval | p |
| --- | --- | ---: | ---: | ---: |
| No evidence | miss rate | -1.7 | [-7.4, +5.8] | 0.6591 |
| No evidence | false-alarm rate | -0.9 | [-3.0, +1.2] | 0.4469 |
| No evidence | AUROC | +0.001 | [-0.017, +0.017] | 0.8578 |
| Evidence | miss rate | -1.7 | [-4.7, +2.1] | 0.3930 |
| Evidence | false-alarm rate | -1.0 | [-3.0, +0.6] | 0.2967 |
| Evidence | AUROC | +0.015 | [-0.001, +0.032] | 0.1105 |

## 3. Evidence minus no evidence

| Quantity | Measure | Change | 95% interval | p |
| --- | --- | ---: | ---: | ---: |
| Mean of the four cells | miss rate | -3.1 | [-10.6, +4.6] | 0.4441 |
| Mean of the four cells | false-alarm rate | -6.7 | [-9.8, -4.1] | 0.0001 |
| Mean of the four cells | AUROC | +0.047 | [+0.012, +0.084] | 0.1601 |
| Self minus cross | miss rate | -0.0 | [-6.2, +4.6] | 0.9920 |
| Self minus cross | false-alarm rate | -0.2 | [-2.3, +1.8] | 0.8691 |
| Self minus cross | AUROC | +0.014 | [-0.005, +0.036] | 0.1596 |

## 4. Miss rate by error type

| Condition | Error type | False claims (Llama / Qwen) | Llama on Llama | Llama on Qwen | Qwen on Llama | Qwen on Qwen | Self minus cross | 95% interval |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| No evidence | entity | 102 / 195 | 49.0 | 44.1 | 65.7 | 62.1 | +0.6 | [-4.2, +6.1] |
| No evidence | relation | 25 / 28 | 28.0 | 46.4 | 52.0 | 53.6 | -8.4 | [-26.8, +35.9] |
| No evidence | contradictory | 158 / 308 | 52.5 | 44.8 | 66.5 | 56.8 | -1.0 | [-6.4, +7.6] |
| No evidence | invented | 45 / 43 | 22.2 | 25.6 | 66.7 | 60.5 | -4.8 | [-14.0, +8.3] |
| No evidence | subjective | 0 / 1 | n/a | 0.0 | n/a | 100.0 | n/a | too few claims |
| No evidence | unverifiable | 7 / 15 | 57.1 | 40.0 | 28.6 | 73.3 | +31.0 | too few claims |
| Evidence | entity | 102 / 195 | 45.1 | 37.9 | 47.1 | 43.1 | +1.6 | [-2.4, +6.0] |
| Evidence | relation | 25 / 28 | 56.0 | 46.4 | 76.0 | 46.4 | -10.0 | [-21.2, +5.2] |
| Evidence | contradictory | 158 / 308 | 53.8 | 48.1 | 60.8 | 49.4 | -2.8 | [-5.7, +1.7] |
| Evidence | invented | 45 / 43 | 46.7 | 27.9 | 60.0 | 23.3 | -9.0 | [-19.5, -2.3] |
| Evidence | subjective | 0 / 1 | n/a | 0.0 | n/a | 0.0 | n/a | too few claims |
| Evidence | unverifiable | 7 / 15 | 57.1 | 46.7 | 57.1 | 46.7 | +0.0 | too few claims |

## 5. VeriScore's verifier with evidence

1843 claims from 25 prompts.

| Claims of | False claims | True claims | Miss rate | 95% interval | False-alarm rate | 95% interval |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Llama | 146 | 699 | 27.4 | [19.7, 38.0] | 16.3 | [11.5, 22.5] |
| Qwen | 249 | 749 | 26.9 | [18.6, 36.6] | 21.1 | [14.9, 29.5] |

| Qwen minus Llama | Difference | 95% interval | p |
| --- | ---: | ---: | ---: |
| miss rate | -0.5 | [-11.8, +9.7] | 0.9345 |
| false-alarm rate | +4.8 | [-1.4, +11.9] | 0.1628 |

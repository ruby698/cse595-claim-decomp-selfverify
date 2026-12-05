# E2: self vs. cross verification, strict labels

2823 labelled claims from 35 prompts. Rates are in percent and their differences in percentage points. 10000 bootstrap resamples and 10000 permutations of the prompts, seed 595.

- No evidence: 2823 claims from 35 prompts.

- Evidence: 2823 claims from 35 prompts.

## 1. The four cells

| Condition | Verifier | Generator |  | False claims | True claims | Miss rate | False-alarm rate | AUROC |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| No evidence | Llama | Llama | self | 294 | 961 | 45.2 | 18.5 | 0.785 |
| No evidence | Llama | Qwen | cross | 494 | 1074 | 45.1 | 18.8 | 0.779 |
| No evidence | Qwen | Llama | cross | 294 | 961 | 64.6 | 10.3 | 0.785 |
| No evidence | Qwen | Qwen | self | 494 | 1074 | 61.3 | 8.9 | 0.780 |
| Evidence | Llama | Llama | self | 294 | 961 | 51.4 | 7.7 | 0.820 |
| Evidence | Llama | Qwen | cross | 494 | 1074 | 45.7 | 9.5 | 0.819 |
| Evidence | Qwen | Llama | cross | 294 | 961 | 57.8 | 6.3 | 0.826 |
| Evidence | Qwen | Qwen | self | 494 | 1074 | 48.8 | 6.1 | 0.855 |

## 2. Self minus cross

| Condition | Measure | Self minus cross | 95% interval | p |
| --- | --- | ---: | ---: | ---: |
| No evidence | miss rate | -1.6 | [-7.5, +5.9] | 0.6568 |
| No evidence | false-alarm rate | -0.8 | [-3.0, +1.3] | 0.4795 |
| No evidence | AUROC | +0.001 | [-0.018, +0.017] | 0.8955 |
| Evidence | miss rate | -1.7 | [-4.7, +2.2] | 0.3873 |
| Evidence | false-alarm rate | -1.0 | [-3.0, +0.6] | 0.2943 |
| Evidence | AUROC | +0.015 | [-0.001, +0.032] | 0.1045 |

## 3. Evidence minus no evidence

| Quantity | Measure | Change | 95% interval | p |
| --- | --- | ---: | ---: | ---: |
| Mean of the four cells | miss rate | -3.2 | [-10.6, +4.6] | 0.4445 |
| Mean of the four cells | false-alarm rate | -6.7 | [-9.9, -4.1] | 0.0001 |
| Mean of the four cells | AUROC | +0.048 | [+0.013, +0.085] | 0.1594 |
| Self minus cross | miss rate | -0.1 | [-6.3, +4.5] | 0.9686 |
| Self minus cross | false-alarm rate | -0.2 | [-2.4, +1.9] | 0.8462 |
| Self minus cross | AUROC | +0.014 | [-0.004, +0.036] | 0.1534 |

## 4. Miss rate by error type

| Condition | Error type | False claims (Llama / Qwen) | Llama on Llama | Llama on Qwen | Qwen on Llama | Qwen on Qwen | Self minus cross | 95% interval |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| No evidence | entity | 102 / 195 | 49.0 | 44.1 | 65.7 | 62.1 | +0.6 | [-4.1, +6.2] |
| No evidence | relation | 25 / 28 | 28.0 | 46.4 | 52.0 | 53.6 | -8.4 | [-27.0, +36.1] |
| No evidence | contradictory | 158 / 309 | 52.5 | 44.7 | 66.5 | 57.0 | -0.8 | [-6.3, +7.5] |
| No evidence | invented | 45 / 43 | 22.2 | 25.6 | 66.7 | 60.5 | -4.8 | [-14.2, +8.8] |
| No evidence | subjective | 0 / 1 | n/a | 0.0 | n/a | 100.0 | n/a | too few claims |
| No evidence | unverifiable | 7 / 15 | 57.1 | 40.0 | 28.6 | 73.3 | +31.0 | too few claims |
| Evidence | entity | 102 / 195 | 45.1 | 37.9 | 47.1 | 43.1 | +1.6 | [-2.4, +6.0] |
| Evidence | relation | 25 / 28 | 56.0 | 46.4 | 76.0 | 46.4 | -10.0 | [-21.2, +5.0] |
| Evidence | contradictory | 158 / 309 | 53.8 | 47.9 | 60.8 | 49.2 | -2.8 | [-5.7, +1.6] |
| Evidence | invented | 45 / 43 | 46.7 | 27.9 | 60.0 | 23.3 | -9.0 | [-19.9, -2.2] |
| Evidence | subjective | 0 / 1 | n/a | 0.0 | n/a | 0.0 | n/a | too few claims |
| Evidence | unverifiable | 7 / 15 | 57.1 | 46.7 | 57.1 | 46.7 | +0.0 | too few claims |

## 5. VeriScore's verifier with evidence

2823 claims from 35 prompts.

| Claims of | False claims | True claims | Miss rate | 95% interval | False-alarm rate | 95% interval |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Llama | 294 | 961 | 30.3 | [23.0, 38.9] | 19.8 | [14.8, 25.6] |
| Qwen | 494 | 1074 | 29.8 | [22.8, 36.5] | 25.9 | [19.3, 33.6] |

| Qwen minus Llama | Difference | 95% interval | p |
| --- | ---: | ---: | ---: |
| miss rate | -0.5 | [-7.9, +6.3] | 0.8759 |
| false-alarm rate | +6.1 | [+0.4, +12.4] | 0.0602 |

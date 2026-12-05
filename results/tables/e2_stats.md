# E2: self vs. cross verification

2898 labelled claims from 35 prompts. Rates are in percent and their differences in percentage points. 10000 bootstrap resamples and 10000 permutations of the prompts, seed 595.

- No evidence: 2898 claims from 35 prompts.

- Evidence: 2898 claims from 35 prompts.

## 1. The four cells

| Condition | Verifier | Generator |  | False claims | True claims | Miss rate | False-alarm rate | AUROC |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| No evidence | Llama | Llama | self | 319 | 961 | 45.8 | 18.5 | 0.780 |
| No evidence | Llama | Qwen | cross | 544 | 1074 | 46.0 | 18.8 | 0.775 |
| No evidence | Qwen | Llama | cross | 319 | 961 | 65.8 | 10.3 | 0.782 |
| No evidence | Qwen | Qwen | self | 544 | 1074 | 63.6 | 8.9 | 0.776 |
| Evidence | Llama | Llama | self | 319 | 961 | 53.6 | 7.7 | 0.815 |
| Evidence | Llama | Qwen | cross | 544 | 1074 | 46.9 | 9.5 | 0.817 |
| Evidence | Qwen | Llama | cross | 319 | 961 | 59.2 | 6.3 | 0.825 |
| Evidence | Qwen | Qwen | self | 544 | 1074 | 51.1 | 6.1 | 0.849 |

## 2. Self minus cross

| Condition | Measure | Self minus cross | 95% interval | p |
| --- | --- | ---: | ---: | ---: |
| No evidence | miss rate | -1.2 | [-6.9, +5.5] | 0.7277 |
| No evidence | false-alarm rate | -0.8 | [-3.0, +1.3] | 0.4795 |
| No evidence | AUROC | -0.001 | [-0.019, +0.017] | 0.9254 |
| Evidence | miss rate | -0.7 | [-3.8, +3.0] | 0.7135 |
| Evidence | false-alarm rate | -1.0 | [-3.0, +0.6] | 0.2943 |
| Evidence | AUROC | +0.011 | [-0.004, +0.028] | 0.2097 |

## 3. Evidence minus no evidence

| Quantity | Measure | Change | 95% interval | p |
| --- | --- | ---: | ---: | ---: |
| Mean of the four cells | miss rate | -2.6 | [-9.8, +4.9] | 0.5208 |
| Mean of the four cells | false-alarm rate | -6.7 | [-9.9, -4.1] | 0.0001 |
| Mean of the four cells | AUROC | +0.048 | [+0.015, +0.085] | 0.1353 |
| Self minus cross | miss rate | +0.5 | [-4.9, +4.8] | 0.8628 |
| Self minus cross | false-alarm rate | -0.2 | [-2.4, +1.9] | 0.8462 |
| Self minus cross | AUROC | +0.012 | [-0.007, +0.032] | 0.2377 |

## 4. Miss rate by error type

| Condition | Error type | False claims (Llama / Qwen) | Llama on Llama | Llama on Qwen | Qwen on Llama | Qwen on Qwen | Self minus cross | 95% interval |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| No evidence | entity | 102 / 195 | 49.0 | 44.1 | 65.7 | 62.1 | +0.6 | [-4.1, +6.2] |
| No evidence | relation | 25 / 28 | 28.0 | 46.4 | 52.0 | 53.6 | -8.4 | [-27.0, +36.1] |
| No evidence | contradictory | 158 / 309 | 52.5 | 44.7 | 66.5 | 57.0 | -0.8 | [-6.3, +7.5] |
| No evidence | invented | 45 / 43 | 22.2 | 25.6 | 66.7 | 60.5 | -4.8 | [-14.2, +8.8] |
| No evidence | subjective | 1 / 3 | 100.0 | 0.0 | 100.0 | 100.0 | +50.0 | too few claims |
| No evidence | unverifiable | 31 / 63 | 51.6 | 52.4 | 67.7 | 82.5 | +7.0 | [-3.9, +20.4] |
| Evidence | entity | 102 / 195 | 45.1 | 37.9 | 47.1 | 43.1 | +1.6 | [-2.4, +6.0] |
| Evidence | relation | 25 / 28 | 56.0 | 46.4 | 76.0 | 46.4 | -10.0 | [-21.2, +5.0] |
| Evidence | contradictory | 158 / 309 | 53.8 | 47.9 | 60.8 | 49.2 | -2.8 | [-5.7, +1.6] |
| Evidence | invented | 45 / 43 | 46.7 | 27.9 | 60.0 | 23.3 | -9.0 | [-19.9, -2.2] |
| Evidence | subjective | 1 / 3 | 100.0 | 33.3 | 100.0 | 66.7 | +16.7 | too few claims |
| Evidence | unverifiable | 31 / 63 | 74.2 | 55.6 | 71.0 | 66.7 | +7.2 | [-4.5, +17.1] |

## 5. VeriScore's verifier with evidence

2898 claims from 35 prompts.

| Claims of | False claims | True claims | Miss rate | 95% interval | False-alarm rate | 95% interval |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Llama | 319 | 961 | 29.2 | [22.4, 37.2] | 19.8 | [14.8, 25.6] |
| Qwen | 544 | 1074 | 28.7 | [21.9, 35.6] | 25.9 | [19.3, 33.6] |

| Qwen minus Llama | Difference | 95% interval | p |
| --- | ---: | ---: | ---: |
| miss rate | -0.5 | [-7.4, +6.3] | 0.8908 |
| false-alarm rate | +6.1 | [+0.4, +12.4] | 0.0602 |

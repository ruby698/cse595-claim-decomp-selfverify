# E2: self vs. cross verification

2898 labelled claims from 35 prompts. Rates are in percent and their differences in percentage points. 10000 bootstrap resamples and 10000 permutations of the prompts, seed 595.

- No evidence: 2898 claims from 35 prompts.

- Evidence: 2898 claims from 35 prompts.

## 1. The four cells

| Condition | Verifier | Generator |  | False claims | True claims | Miss rate | False-alarm rate | AUROC |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| No evidence | Llama | Llama | self | 319 | 961 | 45.8 | 18.5 | 0.780 |
| No evidence | Llama | Qwen | cross | 543 | 1075 | 46.0 | 18.9 | 0.775 |
| No evidence | Qwen | Llama | cross | 319 | 961 | 65.8 | 10.3 | 0.782 |
| No evidence | Qwen | Qwen | self | 543 | 1075 | 63.5 | 8.9 | 0.776 |
| Evidence | Llama | Llama | self | 319 | 961 | 53.6 | 7.7 | 0.815 |
| Evidence | Llama | Qwen | cross | 543 | 1075 | 47.0 | 9.6 | 0.816 |
| Evidence | Qwen | Llama | cross | 319 | 961 | 59.2 | 6.3 | 0.825 |
| Evidence | Qwen | Qwen | self | 543 | 1075 | 51.2 | 6.1 | 0.849 |

## 2. Self minus cross

| Condition | Measure | Self minus cross | 95% interval | p |
| --- | --- | ---: | ---: | ---: |
| No evidence | miss rate | -1.3 | [-6.9, +5.3] | 0.7314 |
| No evidence | false-alarm rate | -0.9 | [-3.0, +1.2] | 0.4469 |
| No evidence | AUROC | -0.000 | [-0.019, +0.017] | 0.9619 |
| Evidence | miss rate | -0.7 | [-3.9, +3.0] | 0.7163 |
| Evidence | false-alarm rate | -1.0 | [-3.0, +0.6] | 0.2967 |
| Evidence | AUROC | +0.011 | [-0.005, +0.028] | 0.2093 |

## 3. Evidence minus no evidence

| Quantity | Measure | Change | 95% interval | p |
| --- | --- | ---: | ---: | ---: |
| Mean of the four cells | miss rate | -2.5 | [-9.8, +4.7] | 0.5148 |
| Mean of the four cells | false-alarm rate | -6.7 | [-9.8, -4.1] | 0.0001 |
| Mean of the four cells | AUROC | +0.048 | [+0.013, +0.085] | 0.1333 |
| Self minus cross | miss rate | +0.6 | [-4.8, +4.9] | 0.8421 |
| Self minus cross | false-alarm rate | -0.2 | [-2.3, +1.8] | 0.8691 |
| Self minus cross | AUROC | +0.012 | [-0.007, +0.033] | 0.2462 |

## 4. Miss rate by error type

| Condition | Error type | False claims (Llama / Qwen) | Llama on Llama | Llama on Qwen | Qwen on Llama | Qwen on Qwen | Self minus cross | 95% interval |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| No evidence | entity | 102 / 195 | 49.0 | 44.1 | 65.7 | 62.1 | +0.6 | [-4.2, +6.1] |
| No evidence | relation | 25 / 28 | 28.0 | 46.4 | 52.0 | 53.6 | -8.4 | [-26.8, +35.9] |
| No evidence | contradictory | 158 / 308 | 52.5 | 44.8 | 66.5 | 56.8 | -1.0 | [-6.4, +7.6] |
| No evidence | invented | 45 / 43 | 22.2 | 25.6 | 66.7 | 60.5 | -4.8 | [-14.0, +8.3] |
| No evidence | subjective | 1 / 3 | 100.0 | 0.0 | 100.0 | 100.0 | +50.0 | too few claims |
| No evidence | unverifiable | 31 / 63 | 51.6 | 52.4 | 67.7 | 82.5 | +7.0 | [-4.4, +20.8] |
| Evidence | entity | 102 / 195 | 45.1 | 37.9 | 47.1 | 43.1 | +1.6 | [-2.4, +6.0] |
| Evidence | relation | 25 / 28 | 56.0 | 46.4 | 76.0 | 46.4 | -10.0 | [-21.2, +5.2] |
| Evidence | contradictory | 158 / 308 | 53.8 | 48.1 | 60.8 | 49.4 | -2.8 | [-5.7, +1.7] |
| Evidence | invented | 45 / 43 | 46.7 | 27.9 | 60.0 | 23.3 | -9.0 | [-19.5, -2.3] |
| Evidence | subjective | 1 / 3 | 100.0 | 33.3 | 100.0 | 66.7 | +16.7 | too few claims |
| Evidence | unverifiable | 31 / 63 | 74.2 | 55.6 | 71.0 | 66.7 | +7.2 | [-4.9, +17.2] |

## 5. VeriScore's verifier with evidence

1910 claims from 25 prompts.

| Claims of | False claims | True claims | Miss rate | 95% interval | False-alarm rate | 95% interval |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Llama | 169 | 699 | 26.0 | [19.2, 35.4] | 16.3 | [11.5, 22.5] |
| Qwen | 293 | 749 | 25.9 | [18.3, 35.5] | 21.1 | [14.9, 29.5] |

| Qwen minus Llama | Difference | 95% interval | p |
| --- | ---: | ---: | ---: |
| miss rate | -0.1 | [-10.6, +10.1] | 0.9854 |
| false-alarm rate | +4.8 | [-1.4, +11.9] | 0.1628 |

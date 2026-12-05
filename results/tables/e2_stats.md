# E2: self vs. cross verification

2898 labelled claims from 35 prompts. Rates are in percent and their differences in percentage points. 10000 bootstrap resamples and 10000 permutations of the prompts, seed 595.

- No evidence: 2898 claims from 35 prompts.

- Evidence: 1910 claims from 25 prompts.

## 1. The four cells

| Condition | Verifier | Generator |  | False claims | True claims | Miss rate | False-alarm rate | AUROC |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| No evidence | Llama | Llama | self | 319 | 961 | 45.8 | 18.5 | 0.780 |
| No evidence | Llama | Qwen | cross | 543 | 1075 | 46.0 | 18.9 | 0.775 |
| No evidence | Qwen | Llama | cross | 319 | 961 | 65.8 | 10.3 | 0.782 |
| No evidence | Qwen | Qwen | self | 543 | 1075 | 63.5 | 8.9 | 0.776 |
| Evidence | Llama | Llama | self | 169 | 699 | 53.3 | 6.2 | 0.858 |
| Evidence | Llama | Qwen | cross | 293 | 749 | 44.0 | 6.0 | 0.844 |
| Evidence | Qwen | Llama | cross | 169 | 699 | 55.6 | 3.7 | 0.870 |
| Evidence | Qwen | Qwen | self | 293 | 749 | 52.9 | 4.1 | 0.873 |

## 2. Self minus cross

| Condition | Measure | Self minus cross | 95% interval | p |
| --- | --- | ---: | ---: | ---: |
| No evidence | miss rate | -1.3 | [-7.0, +5.4] | 0.7168 |
| No evidence | false-alarm rate | -0.9 | [-3.1, +1.2] | 0.4503 |
| No evidence | AUROC | -0.000 | [-0.019, +0.017] | 0.9603 |
| Evidence | miss rate | +3.3 | [-0.4, +6.9] | 0.1856 |
| Evidence | false-alarm rate | +0.3 | [-1.1, +1.7] | 0.6792 |
| Evidence | AUROC | +0.009 | [-0.011, +0.033] | 0.4931 |

## 3. Evidence minus no evidence

| Quantity | Measure | Change | 95% interval | p |
| --- | --- | ---: | ---: | ---: |
| Mean of the four cells | miss rate | -1.9 | [-11.7, +6.9] | 0.7218 |
| Mean of the four cells | false-alarm rate | -6.0 | [-9.3, -3.6] | 0.0001 |
| Mean of the four cells | AUROC | +0.043 | [-0.000, +0.087] | 0.2482 |
| Self minus cross | miss rate | -0.7 | [-7.4, +5.3] | 0.8666 |
| Self minus cross | false-alarm rate | +0.0 | [-2.3, +2.3] | 0.9751 |
| Self minus cross | AUROC | +0.028 | [+0.002, +0.056] | 0.0320 |

## 4. Miss rate by error type

| Condition | Error type | False claims (Llama / Qwen) | Llama on Llama | Llama on Qwen | Qwen on Llama | Qwen on Qwen | Self minus cross | 95% interval |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| No evidence | entity | 102 / 195 | 49.0 | 44.1 | 65.7 | 62.1 | +0.6 | [-4.2, +6.2] |
| No evidence | relation | 25 / 28 | 28.0 | 46.4 | 52.0 | 53.6 | -8.4 | [-26.4, +36.5] |
| No evidence | contradictory | 158 / 308 | 52.5 | 44.8 | 66.5 | 56.8 | -1.0 | [-6.5, +7.6] |
| No evidence | invented | 45 / 43 | 22.2 | 25.6 | 66.7 | 60.5 | -4.8 | [-14.0, +8.9] |
| No evidence | subjective | 1 / 3 | 100.0 | 0.0 | 100.0 | 100.0 | +50.0 | too few claims |
| No evidence | unverifiable | 31 / 63 | 51.6 | 52.4 | 67.7 | 82.5 | +7.0 | [-4.1, +20.9] |
| Evidence | entity | 64 / 131 | 43.8 | 38.9 | 46.9 | 46.6 | +2.3 | [-3.9, +8.5] |
| Evidence | relation | 11 / 19 | 45.5 | 42.1 | 54.5 | 52.6 | +0.7 | [-12.5, +10.6] |
| Evidence | contradictory | 62 / 100 | 54.8 | 38.0 | 58.1 | 47.0 | +2.9 | [-3.3, +9.1] |
| Evidence | invented | 30 / 39 | 50.0 | 28.2 | 60.0 | 25.6 | -6.3 | [-18.8, +0.6] |
| Evidence | subjective | 1 / 3 | 100.0 | 33.3 | 100.0 | 66.7 | +16.7 | too few claims |
| Evidence | unverifiable | 28 / 51 | 78.6 | 62.7 | 71.4 | 74.5 | +9.5 | [-1.4, +21.5] |

## 5. VeriScore's verifier with evidence

1910 claims from 25 prompts.

| Claims of | False claims | True claims | Miss rate | 95% interval | False-alarm rate | 95% interval |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Llama | 169 | 699 | 26.0 | [19.3, 35.6] | 16.3 | [11.6, 22.5] |
| Qwen | 293 | 749 | 25.9 | [18.2, 35.4] | 21.1 | [14.9, 29.4] |

| Qwen minus Llama | Difference | 95% interval | p |
| --- | ---: | ---: | ---: |
| miss rate | -0.1 | [-10.6, +10.2] | 0.9874 |
| false-alarm rate | +4.8 | [-1.5, +11.8] | 0.1540 |

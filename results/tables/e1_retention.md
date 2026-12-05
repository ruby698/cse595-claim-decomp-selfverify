# E1: are wrong numbers dropped more often than other numbers?

Shares are in percent and differences in percentage points. 10000 bootstrap resamples of the responses, seed 595.

## 1. The automatic rules against the reviewed decision, on the wrong numbers

| Data | Wrong numbers | Dropped, reviewed | Dropped, strict rule | Dropped, lenient rule | Lenient rule agrees with the review |
| --- | ---: | ---: | ---: | ---: | ---: |
| FAVA | 146 | 6.8 | 7.5 | 6.2 | 99.3 |
| Our responses | 152 | 29.6 | 42.8 | 20.4 | 90.8 |

## 2. Wrong numbers against unmarked numbers

| Data | Rule | Wrong numbers | Dropped | Unmarked numbers | Dropped | Wrong minus unmarked | 95% interval |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| FAVA | reviewed | 146 | 6.8 | 795 | 12.1 | -5.2 | [-11.7, +1.2] |
| FAVA | lenient | 146 | 6.2 | 795 | 10.9 | -4.8 | [-11.0, +1.5] |
| FAVA | strict | 146 | 7.5 | 795 | 13.1 | -5.5 | [-11.9, +1.2] |
| Our responses | reviewed | 152 | 29.6 | 235 | 18.7 | +10.9 | [-2.1, +22.2] |
| Our responses | lenient | 152 | 20.4 | 235 | 16.6 | +3.8 | [-7.7, +15.4] |
| Our responses | strict | 152 | 42.8 | 235 | 28.5 | +14.3 | [-2.9, +26.5] |
| Our responses, llama-3.1-8b-instruct | reviewed | 55 | 36.4 | 121 | 15.7 | +20.7 | [+0.0, +37.6] |
| Our responses, llama-3.1-8b-instruct | lenient | 55 | 36.4 | 121 | 16.5 | +19.8 | [-1.8, +36.3] |
| Our responses, llama-3.1-8b-instruct | strict | 55 | 36.4 | 121 | 21.5 | +14.9 | [-9.2, +31.5] |
| Our responses, qwen3-8b | reviewed | 97 | 25.8 | 114 | 21.9 | +3.8 | [-16.6, +19.8] |
| Our responses, qwen3-8b | lenient | 97 | 11.3 | 114 | 16.7 | -5.3 | [-20.6, +6.8] |
| Our responses, qwen3-8b | strict | 97 | 46.4 | 114 | 36.0 | +10.4 | [-15.2, +28.9] |

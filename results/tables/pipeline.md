# Extraction and verification together

1252 marked error spans and 2898 claims in 70 responses to 35 prompts. Shares are in percent. 10000 bootstrap resamples of the prompts, seed 595.

## 1. What becomes of a marked error

| Verifier | Responses of |  | Error spans | Lost in extraction | Missed in verification | Caught | 95% interval of caught |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| Llama, no evidence | Llama | self | 399 | 17.5 | 29.1 | 53.4 | [39.1, 67.4] |
| Llama, no evidence | Qwen | cross | 853 | 27.4 | 22.5 | 50.1 | [42.3, 57.2] |
| Qwen, no evidence | Llama | cross | 399 | 17.5 | 45.1 | 37.3 | [27.5, 50.2] |
| Qwen, no evidence | Qwen | self | 853 | 27.4 | 36.7 | 35.9 | [27.6, 42.6] |
| Llama, evidence | Llama | self | 399 | 17.5 | 25.3 | 57.1 | [43.9, 70.4] |
| Llama, evidence | Qwen | cross | 853 | 27.4 | 19.5 | 53.1 | [43.9, 61.4] |
| Qwen, evidence | Llama | cross | 399 | 17.5 | 28.1 | 54.4 | [40.0, 67.9] |
| Qwen, evidence | Qwen | self | 853 | 27.4 | 22.6 | 49.9 | [40.9, 57.4] |
| VeriScore verifier, evidence | Llama |  | 399 | 17.5 | 15.8 | 66.7 | [50.2, 80.6] |
| VeriScore verifier, evidence | Qwen |  | 853 | 27.4 | 11.6 | 61.0 | [53.5, 69.2] |

## 2. Which stage loses more

Of the error spans that are not caught, the share that was already lost in extraction.

| Verifier | Responses of | Not caught | Of these, lost in extraction |
| --- | --- | ---: | ---: |
| Llama, no evidence | Llama | 186 | 37.6 |
| Llama, no evidence | Qwen | 426 | 54.9 |
| Qwen, no evidence | Llama | 250 | 28.0 |
| Qwen, no evidence | Qwen | 547 | 42.8 |
| Llama, evidence | Llama | 171 | 40.9 |
| Llama, evidence | Qwen | 400 | 58.5 |
| Qwen, evidence | Llama | 182 | 38.5 |
| Qwen, evidence | Qwen | 427 | 54.8 |
| VeriScore verifier, evidence | Llama | 133 | 52.6 |
| VeriScore verifier, evidence | Qwen | 333 | 70.3 |

## 3. The factuality score

The share of a generator's claims that the annotation calls true, and that each verifier calls true. "Reported minus annotated" is how far the pipeline's score is from the annotated one, in points.

| Verifier | Claims of | Claims | Annotated true | Called true | Reported minus annotated | 95% interval |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Llama, no evidence | Llama | 1280 | 75.1 | 72.6 | -2.5 | [-8.6, +4.3] |
| Llama, no evidence | Qwen | 1618 | 66.4 | 69.3 | +3.0 | [-3.4, +9.0] |
| Qwen, no evidence | Llama | 1280 | 75.1 | 83.8 | +8.7 | [+1.8, +16.6] |
| Qwen, no evidence | Qwen | 1618 | 66.4 | 81.8 | +15.5 | [+9.6, +21.4] |
| Llama, evidence | Llama | 1280 | 75.1 | 82.7 | +7.6 | [+1.6, +14.1] |
| Llama, evidence | Qwen | 1618 | 66.4 | 75.8 | +9.5 | [+4.7, +14.1] |
| Qwen, evidence | Llama | 1280 | 75.1 | 85.1 | +10.0 | [+3.5, +16.9] |
| Qwen, evidence | Qwen | 1618 | 66.4 | 79.5 | +13.2 | [+8.9, +17.4] |
| VeriScore verifier, evidence | Llama | 1280 | 75.1 | 67.5 | -7.6 | [-12.0, -3.2] |
| VeriScore verifier, evidence | Qwen | 1618 | 66.4 | 58.8 | -7.5 | [-13.0, -2.4] |

## 4. The gap between the generators

The score of Llama's claims minus the score of Qwen's, in points: by the annotation, and as each verifier reports it.

| Verifier | Annotated gap | Reported gap | Reported minus annotated | 95% interval |
| --- | ---: | ---: | ---: | ---: |
| Llama, no evidence | +8.7 | +3.2 | -5.5 | [-11.6, +0.8] |
| Qwen, no evidence | +8.7 | +1.9 | -6.8 | [-13.0, -0.3] |
| Llama, evidence | +8.7 | +6.8 | -1.9 | [-6.7, +2.6] |
| Qwen, evidence | +8.7 | +5.5 | -3.2 | [-8.8, +2.2] |
| VeriScore verifier, evidence | +8.7 | +8.7 | -0.0 | [-5.5, +5.5] |

# Claim Decomposition and Self-Verification for Long-Form Factuality Checking

CSE 595 (Fall 2026) final project, Team 15.

Factuality metrics such as FActScore and VeriScore split a response into claims and verify each claim. We test two ways in which this pipeline can overstate factuality:

1. **Decomposition.** When a response contains a known error, does the claim extractor keep it, drop it, or rewrite it into a correct statement? Is wrong information dropped more often than correct information? Does this change when the extractor is the model that wrote the response?
2. **Self-verification.** Does a model miss more errors when it verifies its own responses than when it verifies another model's? Does retrieved evidence close the gap?

## Status

As of Nov 20:

| Step | State | Where |
|---|---|---|
| Parse the FAVA annotations into error spans | Done | `scripts/prepare_fava.py` |
| Generate 300 responses with Llama-3.1-8B and Qwen3-8B | Done | `results/responses/` |
| Extract claims with VeriScore's extractor: 285 FAVA responses and 70 of ours | Done | `results/claims/veriscore/` |
| Annotate the errors in 70 of our responses | Guide and files are ready; the calibration round is next | `annotation/` |
| E1: align claims to the FAVA error spans | Not started | |
| E2: self and cross verification | Not started | |
| Evidence condition, VeriScore verifier baseline, statistics | Not started | |

## Experiments

| | Data | Models | Main measurement |
|---|---|---|---|
| **E1 Decomposition** | FAVA human error spans | VeriScore extractor; later each generator as its own extractor | Share of error spans kept, dropped, or silently corrected; retention of wrong vs. correct assertions |
| **E2 Self-verification** | New responses to FAVA prompts, annotated by us in FAVA format | Llama-3.1-8B-Instruct and Qwen3-8B as generators and verifiers; VeriScore verifier as external baseline | Miss rate on false claims and false-alarm rate on true claims, self vs. cross, with and without evidence |

E2 is a 2x2 cross: each model verifies claims from its own responses and from the other model's, on the same human-labelled claims. The self effect is the diagonal contrast, which cancels "this generator makes harder errors" and "this verifier is lenient overall".

## Repository layout

```
README.md
requirements.txt
.env.example                template for HF_TOKEN and SERPER_KEY_PRIVATE

scripts/                    data preparation and annotation tooling; standard library only
  prepare_fava.py           download FAVA, parse its tags into error spans, list the unique prompts
  annotate.py               create, check, and export our annotation files

src/                        pipeline steps that run models
  generate.py               responses to the 150 FAVA prompts from one generator (MLX, Apple Silicon)
  extract.py                claim extraction with VeriScore's fine-tuned extractor (NVIDIA GPU)
  plain_text.py             optional: Markdown to plain text, for a robustness check

annotation/                 annotation guide (README.md), one folder per annotator, exported labels
results/
  responses/                the 300 generated responses, as the models wrote them
  claims/veriscore/         the extracted claims and a record of the run (README.md)

data/                       not in git; rebuilt by scripts/prepare_fava.py
logs/                       not in git
private/                    not in git; course handouts, the proposal, personal notes
```

Planned, added as the work lands:

```
src/align.py                map claims to error spans: kept, dropped, or corrected
src/verify.py               self and cross verification, with and without evidence
src/stats.py                paired comparisons, bootstrap and permutation tests
results/                    verdicts, tables, figures
```

## Running each step

Nothing has to be rerun: the outputs of the finished steps are in `results/`.

| Step | Command | Needs |
|---|---|---|
| Prepare FAVA | `python scripts/prepare_fava.py` | Any machine; writes `data/` |
| Generate responses | `python src/generate.py --generator qwen3-8b` (about 100 minutes) and `--generator llama-3.1-8b-instruct` (about 55 minutes) | Apple Silicon Mac with about 20 GB of free memory; `pip install mlx-lm==0.32.2` |
| Extract claims | `python src/extract.py --backend peft --source fava`, then `--source new --ranks 1-35` (about 4 hours) | NVIDIA GPU; setup in `results/claims/veriscore/README.md` |
| Annotate | `python scripts/annotate.py check --annotator NAME` | Any machine; see `annotation/README.md` |

The evidence condition will need a Serper key in `.env` (copy `.env.example`). The free tier is enough for the annotated subset.

## Data and results so far

### FAVA

Numbers from `scripts/prepare_fava.py` on `fava-uw/fava-data/annotations.json`:

- 460 annotation records, but only **285 unique responses** (128 ChatGPT, 157 Llama-2-Chat). 142 responses were annotated by two or more people, and those annotations often disagree.
- **150 unique prompts**, which we reuse to generate new responses.
- 1,147 error spans. 581 carry a correction (`<mark>`), which lets us detect a silently corrected claim by string match.
- **246 spans (21%) have a boundary that cuts through a word.** These need repair or exclusion before alignment.
- In 37 records the `output` field is a different response than the annotated text. Always use the text rebuilt from `annotated`.
- The Llama subset does not say whether a response came from the 7B or the 70B model, and `gpt-3.5-turbo-0301` is retired. FAVA therefore cannot support a strict same-model experiment, which is why E2 uses newly generated responses.

### Generated responses

`results/responses/qwen3-8b.jsonl` and `results/responses/llama-3.1-8b-instruct.jsonl` hold one response per FAVA prompt (150 each), generated on Nov 13. Every line also stores the settings, the rendered prompt, the seed, and the model revision.

- **Prompts go in verbatim,** with no system prompt and no length or format instruction, so the responses are comparable to FAVA's originals.
- **Weights:** full-precision bf16 MLX conversions, `mlx-community/Qwen3-8B-bf16` and `mlx-community/Meta-Llama-3.1-8B-Instruct-bf16`. Neither is gated. Self-verification must load these same weights.
- **Sampling:** each developer's recommended values. Llama 3.1: temperature 0.6, top-p 0.9. Qwen3 with thinking mode off: temperature 0.7, top-p 0.8, top-k 20.
- **Length cap:** 2,048 tokens. `finish_reason` is `length` when a response hit the cap.

| | Median words | 10th-90th percentile | Hit the cap | Markdown |
|---|---|---|---|---|
| Qwen3-8B | 478 | 122-756 | 1 | headings in 121, lists in 135, tables in 29 |
| Llama-3.1-8B | 280 | 24-494 | 3 | headings in 4, lists in 93, no tables |
| FAVA Llama-2-Chat (157) | 304 | 111-471 | | plain text |
| FAVA ChatGPT (128) | 168 | 56-288 | | plain text |

- **127 of the 150 prompts are usable for annotation:** both models gave a complete response of at least 50 words. Four responses hit the cap, on three prompts (`d0930380bb`, `ddea542082`, `6e78d534a8`). On 20 prompts Llama declined or answered in under 50 words.
- **The responses contain Markdown, and we keep it.** Annotation and claim extraction use the raw output, as prior work does. `src/plain_text.py` produces a plain-text version for checking how much the Markdown affects extraction.
- `annotation/sample.jsonl` holds the 127 usable prompts in a fixed random order. The first N are a random sample for any N.

### Extracted claims

`results/claims/veriscore/` holds the claims that VeriScore's fine-tuned extractor (`SYX/mistral_based_claim_extractor`) produced on Nov 18-19:

| | Responses | Sentences | Claims |
|---|---:|---:|---:|
| FAVA, all unique responses | 285 | 3,660 | 7,607 |
| Ours, both models' responses to the first 35 prompts of `annotation/sample.jsonl` | 70 | 1,416 | 2,898 |

`results/claims/veriscore/README.md` records the command, the versions, the checks we made, and one difference from VeriScore's own setup: the model was loaded with Transformers and PEFT instead of Unsloth.

Three properties of the extractor that the alignment code has to handle:

- **A claim does not always come from the sentence it is listed under,** because the model sees the whole response. Match claims against the whole response, not by sentence index.
- **Markdown blocks lose content.** VeriScore splits sentences with spaCy, which often returns a heading with all its list items as one sentence. Our responses have 29 such sentences of more than 80 words. They give one claim per 18 words; sentences of 10-40 words give one claim per 9 words.
- **Claims can add or change details.** "Over the next year" became "in 1940".

## Plan

The roles follow the proposal. They were assigned at random on Nov 20 for the remaining work. All three of us annotate.

| Role | Who | Work |
|---|---|---|
| **A** | cheng | Data, extraction, decomposition analysis (E1) |
| **B** | xinqi | Verification experiments (E2) |
| **C** | victor | Annotation coordination, metrics, statistics |

The dates below are proposed.

### Done

- [x] FAVA download and span parsing
- [x] 300 responses from both models, with all settings saved
- [x] Decision to annotate and extract on the raw output; plain text only as a robustness check (Nov 18)
- [x] Claims for all 285 FAVA responses and for 70 of our responses, checked and rerun on a subset
- [x] Fixed random order of the 127 usable prompts
- [x] Annotation guide, one folder of files per annotator, and a script that checks and exports the labels

### Now, to Nov 23

- [ ] All: calibration round, six files each; then a meeting to settle disagreements, update the guide, and fix the size of the main round
- [ ] A: decide how to merge multiple FAVA annotations per response and how to treat spans that cut a word
- [ ] A: align claims to FAVA error spans as kept, dropped, or corrected; check about 100 alignments by hand
- [ ] B: verifier prompt and output parser; pilot on 20 FAVA responses to see whether the 8B verifiers flag a reasonable share of the known errors
- [ ] All: get a Serper key

### Nov 24-30

- [ ] All: main annotation round
- [ ] C: agreement on the shared prompts, settling of disagreements, final labels
- [ ] A: E1 tables; generator-as-extractor arm
- [ ] A, C: mark correct assertions in about 40 FAVA responses, to compare retention of wrong and correct information
- [ ] B: map the claims of our responses to the labels; self and cross verification without evidence, then with evidence; VeriScore verifier baseline

### Dec 1-2

- [ ] C: self vs. cross difference with response-level bootstrap intervals and a permutation test; breakdown by error type
- [ ] All: error analysis on missed and silently corrected errors
- [ ] Results frozen on Dec 2

### Dec 3-16

- [ ] Slides by Dec 6; presentation on Dec 7 or 9
- [ ] Final report in ACL format, 10 pages for a team of three, with the Team ID after the author list and a link to this repository
- [ ] Repository made public; report submitted to OpenReview and Canvas by Dec 16

### Scope

- **Must:** E1 on FAVA with the VeriScore extractor; E2 2x2 without evidence; paired statistics.
- **Should:** evidence condition; wrong vs. correct retention; VeriScore verifier baseline; generator-as-extractor.
- **Stretch:** source-span checker; self-correction experiment.

### Risks

- **Annotation is the critical path.** E2 has no ground truth until our responses are labelled. The 70 responses have about 29,000 words, and every statement has to be checked.
- **Floor effect.** Small verifiers may label nearly everything "supported", which would hide any self vs. cross difference. The pilot on 20 responses decides whether to add a reasoning step to the verifier prompt.
- **Sample size.** We expect the 70 responses to give roughly 180 error spans, close to the minimum for the main comparison. Pool both generators for the main test.
- **Retired defaults.** VeriScore defaults to OpenAI models that are no longer served. We use the fine-tuned open-source extractor and verifier (`SYX/mistral_based_claim_extractor`, `SYX/llama3_based_claim_verifier`).
- **Family overlap.** The VeriScore verifier is a fine-tuned Llama-3, so it is not a neutral judge of Llama-3.1 responses. Report it as a baseline, not as ground truth.
- **The VeriScore verifier samples by default.** Its base model's generation settings are temperature 0.6 and top-p 0.9, so two runs can give different labels. Turn sampling off before using it as a baseline. Like the extractor, it needs the NVIDIA machine.

## Course deadlines

| Date | Item |
|---|---|
| Dec 7 and 9 | In-class presentations |
| Dec 11 | Reviews of two presentations (individual) |
| Dec 16 | Final report on OpenReview and Canvas |

## Acknowledgments

Built on [FAVA](https://huggingface.co/datasets/fava-uw/fava-data) (Mishra et al., 2024) and [VeriScore](https://github.com/Yixiao-Song/VeriScore) (Song et al., 2024).

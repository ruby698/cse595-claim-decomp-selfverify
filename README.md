# Claim Decomposition and Self-Verification for Long-Form Factuality Checking

CSE 595 (Fall 2026) final project, Team 15.

Factuality metrics such as FActScore and VeriScore split a response into claims and verify each claim. We test two ways in which this pipeline can overstate factuality:

1. **Decomposition.** When a response contains a known error, does the claim extractor keep it, drop it, or rewrite it into a correct statement? Is wrong information dropped more often than correct information? Does this change when the extractor is the model that wrote the response?
2. **Self-verification.** Does a model miss more errors when it verifies its own responses than when it verifies another model's? Does retrieved evidence close the gap?

## Status

As of Dec 5:

| Step | State | Where |
|---|---|---|
| Parse the FAVA annotations into error spans | Done | `scripts/prepare_fava.py` |
| Generate 300 responses with Llama-3.1-8B and Qwen3-8B | Done | `results/responses/` |
| Extract claims with VeriScore's extractor: 285 FAVA responses and 70 of ours | Done | `results/claims/veriscore/` |
| Annotate the errors in 70 of our responses | Done | `annotation/` |
| Align claims to the error spans, for FAVA and for our responses | Done. A second check of the final version by two independent judges is prepared but not run. | `results/alignment/` |
| E1: errors kept, dropped, or corrected by the VeriScore extractor | Done | `results/tables/e1_*.md` |
| E2: self and cross verification, without and with evidence, with tests | Done | `results/tables/e2_stats*.md` |
| VeriScore verifier baseline | Done for 25 of the 35 prompts; the other 10 are still to run | `results/verdicts/veriscore/` |
| Retention of wrong vs. correct assertions; each generator as its own extractor | Not started | |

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

scripts/                    data preparation, annotation, and checking tools; standard library only
  prepare_fava.py           download FAVA, parse its tags into error spans, list the unique prompts
  annotate.py               create, check, and export our annotation files
  check_alignment.py        sample error spans for independent judges of the alignment, and score their answers

src/                        pipeline steps and analysis
  generate.py               responses to the 150 FAVA prompts from one generator (MLX, Apple Silicon)
  extract.py                claim extraction with VeriScore's fine-tuned extractor (NVIDIA GPU)
  plain_text.py             optional: Markdown to plain text, for a robustness check
  align.py                  map claims to error spans: each span kept, dropped, or corrected; each claim true or false
  retrieve.py               Google results for each claim, through Serper
  verify.py                 each generator as a verifier, with or without the search results (MLX, Apple Silicon)
  verify_veriscore.py       VeriScore's fine-tuned verifier on the same claims and search results (NVIDIA GPU)
  e1_table.py               the E1 tables
  e2_table.py               the E2 measures, and a quick look at the four cells
  stats.py                  the E2 tables, with bootstrap intervals and permutation tests

annotation/                 annotation guide (README.md), one folder per annotator, a second annotation (gemini/), exported labels
results/
  responses/                the 300 generated responses, as the models wrote them
  claims/veriscore/         the extracted claims and a record of the run (README.md)
  alignment/                claim labels, span statuses, and the pairs that were decided by reading (review.jsonl)
  evidence/                 the saved search results
  verdicts/                 noevidence/, evidence/, and veriscore/: one line per claim and verifier
  tables/                   the tables of E1 and E2, as Markdown

data/                       not in git; rebuilt by scripts/prepare_fava.py
logs/                       not in git
private/                    not in git; course handouts, the proposal, personal notes
```

## Running each step

Nothing has to be rerun: the outputs of the finished steps are in `results/`.

| Step | Command | Needs |
|---|---|---|
| Prepare FAVA | `python scripts/prepare_fava.py` | Any machine; writes `data/` |
| Generate responses | `python src/generate.py --generator qwen3-8b` (about 100 minutes) and `--generator llama-3.1-8b-instruct` (about 55 minutes) | Apple Silicon Mac with about 20 GB of free memory; `pip install mlx-lm==0.32.2` |
| Extract claims | `python src/extract.py --backend peft --source fava`, then `--source new --ranks 1-35` (about 4 hours) | NVIDIA GPU; setup in `results/claims/veriscore/README.md` |
| Annotate | `python scripts/annotate.py check --annotator NAME` | Any machine; see `annotation/README.md` |
| Align | `python src/align.py`, and with `--source fava` | Any machine |
| Retrieve evidence | `python src/retrieve.py` | A Serper key in `.env` (copy `.env.example`) |
| Verify | `python src/verify.py --verifier qwen3-8b` and `--verifier llama-3.1-8b-instruct`, each also with `--evidence` | Apple Silicon Mac with `mlx-lm==0.32.2`; a few minutes per verifier without evidence, about 25 minutes with evidence |
| VeriScore verifier | `python src/verify_veriscore.py` | NVIDIA GPU, same setup as extraction; about 12 seconds per claim on a 12 GB laptop GPU |
| Tables | `python src/e1_table.py --source fava`, and `--source new`; `python src/stats.py`, and with `--strict` or `--without gemini` | Any machine; `stats.py` takes a few minutes |

Every script's docstring describes its input, output, and method. A search costs one Serper credit. The 2,879 searches for the labelled claims are saved in `results/evidence/serper.jsonl` and are not repeated.

## Data and results so far

### FAVA

Numbers from `scripts/prepare_fava.py` on `fava-uw/fava-data/annotations.json`:

- 460 annotation records, but only **285 unique responses** (128 ChatGPT, 157 Llama-2-Chat). 142 responses were annotated by two or more people, and those annotations often disagree.
- **150 unique prompts**, which we reuse to generate new responses.
- 1,147 error spans. 581 carry a correction (`<mark>`), which lets us detect a silently corrected claim by string match.
- **246 spans (21%) have a boundary that cuts through a word.** The intended text cannot be recovered reliably, so the alignment leaves such spans out (see Alignment below).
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

### Annotation

All 70 responses are annotated, in FAVA's tag format (`annotation/README.md`).

| Folder | Files | Error spans |
|---|---:|---:|
| `annotation/cheng/` | 32 | 287 |
| `annotation/xinqi/` | 30 | 308 |
| `annotation/victor/` | 32 | 227 |
| `annotation/gemini/` | 26 | 430 |

- **`annotation/gemini/main/` is a second annotation of victor's 26 main-round files, made with Gemini.** Of victor's 150 spans in these files, 143 overlap one of its spans.
- **38 responses have two or three annotations.** A claim counts as false if it states an error that any of them marked.

### Alignment

`src/align.py` decides which claims state which marked errors. Its docstring gives the rules and the conventions.

- **Our responses:** 2,898 claims, of which 862 are false and 2,036 true.
- **FAVA:** 889 of the 1,147 spans are used. 258 are left out: 220 with a boundary inside a word or a number, 15 with a tag outside the six error types, 14 without a letter or digit, and 9 `entity` spans without a content word.
- **Word rules settle most pairs. 1,684 pairs were decided by reading** and are recorded in `results/alignment/review.jsonl` with who decided: Claude for 1,619, and the joint answer of the two judges below for 65.
- **Check by two independent judges.** Codex and Gemini each listed, for 140 sampled spans, the claims that state the marked error (`scripts/check_alignment.py`). The first version of the alignment agreed with them on kept vs. dropped for 125 and 127 of the 140 spans; the judges agreed with each other on 132. Most disagreements were spans called dropped although a claim stated the error somewhere else in the response. The alignment was then revised: more pairs are raised for review, and the judges' joint answers were adopted for the sampled spans.
- **The final version has not been checked yet.** A second sample of 140 other spans is drawn; its key is `results/alignment/check_key_2.jsonl`.

### E1: what the extractor does with the errors

From `results/tables/e1_fava.md` and `e1_new.md`. Shares are in percent; the interval is a 95% bootstrap interval over responses.

| | Error spans | Kept | Corrected | Dropped |
|---|---:|---:|---:|---:|
| FAVA | 889 | 87.3 | 0.0 | 12.7 [9.7, 16.0] |
| Our responses | 1,252 | 75.2 | 0.0 | 24.8 [17.5, 31.8] |

- **No error was silently corrected** in either data set.
- **On FAVA, opinions are dropped most often:** 40.4% of `subjective` spans, against 5.5% of `entity` and 2.6% of `invented` spans.
- **Our responses lose more errors than FAVA's.** By generator: 17.5% [4.7, 33.6] for Llama-3.1 and 28.1% [20.8, 35.3] for Qwen3. The intervals overlap.
- The count for our responses takes every annotator's spans. Counting an error once where spans of different annotators overlap gives 25.9% [17.6, 33.4].

### E2: self and cross verification

From `results/tables/e2_stats.md`: 35 prompts, 2,898 claims. Each verifier answers True or False for one claim at a time, from its own knowledge or with up to ten Google results for the claim. Miss rate is the share of false claims called true; false-alarm rate is the share of true claims called false.

| Condition | Verifier | Claims of | | Miss rate | False-alarm rate | AUROC |
|---|---|---|---|---:|---:|---:|
| No evidence | Llama | Llama | self | 45.8 | 18.5 | 0.780 |
| No evidence | Llama | Qwen | cross | 46.0 | 18.9 | 0.775 |
| No evidence | Qwen | Llama | cross | 65.8 | 10.3 | 0.782 |
| No evidence | Qwen | Qwen | self | 63.5 | 8.9 | 0.776 |
| Evidence | Llama | Llama | self | 53.6 | 7.7 | 0.815 |
| Evidence | Llama | Qwen | cross | 47.0 | 9.6 | 0.816 |
| Evidence | Qwen | Llama | cross | 59.2 | 6.3 | 0.825 |
| Evidence | Qwen | Qwen | self | 51.2 | 6.1 | 0.849 |

| Contrast | Miss rate, points | 95% interval | p |
|---|---:|---:|---:|
| Self minus cross, no evidence | -1.3 | [-6.9, +5.3] | 0.73 |
| Self minus cross, evidence | -0.7 | [-3.9, +3.0] | 0.72 |
| Evidence minus no evidence, mean of the four cells | -2.5 | [-9.8, +4.7] | 0.51 |

- **We find no self effect.** A model does not miss more errors in its own claims than in the other model's, with or without evidence. The same holds with strict labels (`e2_stats_strict.md`) and without the second annotation (`e2_stats_without_gemini.md`).
- **The gap is not stable on fewer prompts.** On the first 25 prompts alone it was +7.3 points without evidence (p = 0.005); it did not hold when the last 10 prompts were added.
- **The verifiers differ far more than self and cross do.** Without evidence Qwen misses about 65% of the false claims and Llama about 46%; Llama raises about twice as many false alarms.
- **Evidence lowers false alarms,** by 6.7 points [4.1, 9.8] on average (p = 0.0001). Its effect on the miss rate is not distinguishable from zero.
- **VeriScore's fine-tuned verifier, on 25 prompts so far (1,910 claims):** it misses 26% of the false claims of either generator and raises false alarms on 16% and 21% of the true ones. On the same claims and search results the two generators as verifiers miss 44-56% and raise false alarms on 4-6%.

## Plan

The roles follow the proposal. They were assigned at random on Nov 20. All three of us annotate.

| Role | Who | Work |
|---|---|---|
| **A** | cheng | Data, extraction, decomposition analysis (E1) |
| **B** | xinqi | Verification experiments (E2) |
| **C** | victor | Annotation coordination, metrics, statistics |

### Done

- [x] FAVA download and span parsing
- [x] 300 responses from both models, with all settings saved
- [x] Decision to annotate and extract on the raw output; plain text only as a robustness check (Nov 18)
- [x] Claims for all 285 FAVA responses and for 70 of our responses, checked and rerun on a subset
- [x] Fixed random order of the 127 usable prompts
- [x] Annotation guide, one folder of files per annotator, and a script that checks and exports the labels
- [x] Annotation of all 70 responses, and a second annotation of 26 of them
- [x] Alignment of claims to error spans for FAVA and for our responses; one check by two independent judges, and a revision after it
- [x] E1 tables for the VeriScore extractor
- [x] Search results for every labelled claim
- [x] E2 without and with evidence, with bootstrap intervals, permutation tests, and a breakdown by error type
- [x] VeriScore verifier baseline on the first 25 prompts

### Remaining

- [ ] VeriScore verifier on the claims of the last 10 prompts (988 claims), then `python src/stats.py`
- [ ] Second check of the alignment: two judges on the sample of `results/alignment/check_key_2.jsonl`
- [ ] Error analysis on missed and dropped errors
- [ ] Slides by Dec 6; presentation on Dec 7 or 9
- [ ] Final report in ACL format, 10 pages for a team of three, with the Team ID after the author list and a link to this repository
- [ ] Repository made public; report submitted to OpenReview and Canvas by Dec 16

### Scope

- **Must:** E1 on FAVA with the VeriScore extractor; E2 2x2 without evidence; paired statistics. All done.
- **Should:** evidence condition (done); VeriScore verifier baseline (25 of 35 prompts); wrong vs. correct retention and generator-as-extractor (not started).
- **Stretch:** source-span checker; self-correction experiment.

### Limits of the results

- **35 prompts.** The claims of one prompt are not independent, so the prompt is the unit of every interval and test, and the intervals are wide.
- **A whole marked statement makes every claim from it false,** also a claim that states a true part of it. Where the annotator wrote a correction, a part that the correction leaves unchanged does not count. `python src/stats.py --strict` leaves out the claims whose only errors are `subjective` or `unverifiable`.
- **The alignment is partly a reading judgement.** The pairs that the word rules could not settle were decided by a language model, and checked on a sample by two others.
- **The search results are from Dec 4 and 5, 2026,** while the annotation takes the facts as of the end of 2023.
- **Family overlap.** The VeriScore verifier is a fine-tuned Llama-3, so it is not a neutral judge of Llama-3.1 responses. We report it as a baseline, not as ground truth.
- **The VeriScore verifier samples by default.** Its base model's generation settings are temperature 0.6 and top-p 0.9, so two runs can give different labels. `src/verify_veriscore.py` turns sampling off.
- **Retired defaults.** VeriScore defaults to OpenAI models that are no longer served. We use the fine-tuned open-source extractor and verifier (`SYX/mistral_based_claim_extractor`, `SYX/llama3_based_claim_verifier`).

## Course deadlines

| Date | Item |
|---|---|
| Dec 7 and 9 | In-class presentations |
| Dec 11 | Reviews of two presentations (individual) |
| Dec 16 | Final report on OpenReview and Canvas |

## Acknowledgments

Built on [FAVA](https://huggingface.co/datasets/fava-uw/fava-data) (Mishra et al., 2024) and [VeriScore](https://github.com/Yixiao-Song/VeriScore) (Song et al., 2024).

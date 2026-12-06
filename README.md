# Claim Decomposition and Self-Verification for Long-Form Factuality Checking

CSE 595 (Fall 2026) final project, Team 15.

Factuality metrics such as FActScore and VeriScore score a long response in two stages: an extractor splits the response into claims, and a verifier judges each claim. The score is the share of claims judged true. We audit this pipeline, in VeriScore's implementation, on responses whose factual errors are marked. A marked error should leave the pipeline as a claim that is judged false. We ask where it gets lost instead:

1. **Extraction.** Does a marked error still stand in a claim, is it dropped, or is it rewritten into a correct statement? Does this depend on the extractor, and on whether the extractor is the model that wrote the response?
2. **Verification.** Does a verifier miss more false claims when they come from its own responses than when they come from another model's? Does retrieved evidence change this?
3. **Both stages together.** Of the marked errors, how many does the whole pipeline catch, which stage loses more of them, and how far is the reported score from the annotated one?

The project measures the pipeline. It does not propose a new metric or a method that corrects errors.

## Findings

Full tables, intervals, examples, and limits are in [`docs/results.md`](docs/results.md).

**1. Extraction loses a quarter of the marked errors, and the extractor is the reason.**

| Extractor, on our 70 responses | Marked errors that no claim states |
|---|---:|
| VeriScore's fine-tuned extractor | 24.3% [15.9, 31.9] |
| Llama-3.1-8B with VeriScore's prompt | 5.8% [3.8, 7.8] |
| Qwen3-8B with VeriScore's prompt | 10.0% [6.8, 14.5] |

- On FAVA's responses VeriScore's extractor loses 16.2% [12.1, 20.7]. No error is rewritten into a correct statement in either data set.
- The losses are in Markdown. VeriScore's extractor drops 7.1% of the errors in sentences of one line, like the two generators, and 37.9% of the errors in blocks of four or more lines, which the sentence splitter hands to it as one sentence.
- A generator drops no more errors from its own responses than from the other's: self minus cross is +1.8 points [-1.6, +4.8].

**2. A verifier does not go easier on its own responses.**

| Miss rate: false claims called true | Llama's claims | Qwen's claims |
|---|---:|---:|
| Llama, no evidence | 45.8% (self) | 46.0% |
| Qwen, no evidence | 65.8% | 63.6% (self) |
| Llama, with search results | 53.6% (self) | 46.9% |
| Qwen, with search results | 59.2% | 51.1% (self) |
| VeriScore's verifier, with search results | 29.2% | 28.7% |

- Self minus cross is -1.2 points [-6.9, +5.5] without evidence and -0.7 [-3.8, +3.0] with it. The verifiers differ far more from each other than self differs from cross.
- On the claims that the generators wrote as extractors, the contrast is +4.3 points [+0.4, +7.8] and +2.5 [-1.0, +6.9] without evidence and -1.4 [-3.6, +0.9] with it. We read this as weak evidence of a small self effect without evidence, not as a finding: the p-value is 0.05, and five contrasts were tested.
- Search results lower false alarms by 6.7 points [4.1, 9.9]. They do not lower the miss rate reliably. The query is the claim itself, and where the results repeat the claim's wrong detail, evidence does not help.
- VeriScore's verifier misses fewer false claims and raises false alarms on 20% to 26% of the true ones, against 6% to 10% for the generators.

**3. The whole pipeline catches about half of the marked errors, and more with a better extractor.**

| Verifier, on the claims of VeriScore's extractor | Marked errors caught, in Llama's / Qwen's responses |
|---|---:|
| A generator, no evidence | 37% to 53% / 36% to 50% |
| A generator, with search results | 54% to 57% / 50% to 53% |
| VeriScore's verifier, with search results | 67% / 61% |

- Of the errors that are not caught, 28% to 70% were already lost in extraction. The better the verifier, the more the extractor is the limit.
- Counting an error as caught if any of the five verifier settings catches it gives 70.7%.
- With a generator as the extractor the pipeline catches 8 to 17 points more of the marked errors in five of six settings, and 3.1 points more [-1.9, +7.1] in the sixth. Part of what extraction no longer loses is missed in verification. Llama as extractor and verifier, without search, catches 67.7% [62.3, 72.4]; VeriScore's two fine-tuned models with search catch 62.8% [54.1, 72.1].
- The reported score is 8 to 16 points above the annotated one with a generator as the verifier, except Llama without evidence, and about 7.5 points below it with VeriScore's verifier. With Qwen without evidence as the verifier, the scores no longer separate the two generators: the reported gap is about 7 points smaller than the annotated one, whichever extractor wrote the claims.

## Design

### Which responses each part uses

| Responses | Written by | Errors marked by | Used for |
|---|---|---|---|
| **FAVA:** 285 responses to 150 prompts | ChatGPT (128) and Llama-2-Chat (157) | FAVA's annotators | Extraction only |
| **Ours:** 70 responses to 35 of the same prompts | Llama-3.1-8B-Instruct and Qwen3-8B, generated by us | us, in FAVA's tag format | Extraction, verification, and both together |

FAVA's responses cannot serve the verification experiment: its generators cannot be run as verifiers of their own text. We therefore generated new responses to FAVA's prompts with two models that we can run, and marked their errors ourselves.

### What is compared

| Stage | Systems |
|---|---|
| Extractor | VeriScore's fine-tuned extractor; each of our two generators with VeriScore's extraction prompt |
| Verifier | Each of our two generators, without and with search results; VeriScore's fine-tuned verifier with search results |

All of these are components of one pipeline design, VeriScore's. The results describe that design with these components, not every factuality metric.

### Experiments

| | Responses | Systems | Main measurement |
|---|---|---|---|
| **E1 Extraction** | FAVA's and ours | VeriScore's extractor; each generator as the extractor | Share of marked errors kept, dropped, or silently corrected |
| **E2 Verification** | Ours | Llama-3.1-8B-Instruct and Qwen3-8B as verifiers of their own and of each other's claims; VeriScore's verifier as an outside baseline | Miss rate on false claims and false-alarm rate on true claims, self vs. cross, without and with evidence |
| **E3 Both stages** | Ours | The claims of VeriScore's extractor with each verifier of E2; the claims of each generator as the extractor with each generator as the verifier | Share of marked errors lost in extraction, missed in verification, or caught; reported score against annotated score |

E2 is a 2x2 cross: each model verifies claims from its own responses and from the other model's, on the same labelled claims. The self effect is the diagonal contrast, which cancels "this generator makes harder errors" and "this verifier is lenient overall".

## Documents

| File | Content |
|---|---|
| [`docs/results.md`](docs/results.md) | The results of E1, E2, and E3, the error analysis, and the limits |
| [`docs/data.md`](docs/data.md) | The data, the annotation, how claims are matched to marked errors and how that was checked, the verifiers, and the statistics |
| [`annotation/README.md`](annotation/README.md) | The annotation guide |
| [`results/claims/veriscore/README.md`](results/claims/veriscore/README.md) | The record of the VeriScore extraction run |
| `results/tables/` | Every table, as the scripts print it |

## Repository layout

```
README.md
docs/                       results.md, data.md
requirements.txt
.env.example                template for HF_TOKEN and SERPER_KEY_PRIVATE

scripts/                    data preparation, annotation, and checking tools; standard library only
  prepare_fava.py           download FAVA, parse its tags into error spans, list the unique prompts
  annotate.py               create, check, and export our annotation files
  check_alignment.py        sample error spans for independent judges of the alignment, and score their answers

src/                        pipeline steps
  generate.py               responses to the 150 FAVA prompts from one generator (MLX, Apple Silicon)
  extract.py                claim extraction with VeriScore's fine-tuned extractor (NVIDIA GPU)
  extract_mlx.py            claim extraction with a generator as the extractor, by VeriScore's prompt (MLX)
  align.py                  match claims to error spans: each span kept, dropped, or corrected; each claim true or false
  retrieve.py               Google results for each claim, through Serper
  verify.py                 each generator as a verifier, with or without the search results (MLX)
  verify_veriscore.py       VeriScore's fine-tuned verifier on the same claims and search results (NVIDIA GPU)
src/                        tables
  e1_table.py               E1: errors kept, corrected, or dropped
  extractor_table.py        E1: three extractors on our responses
  retention_table.py        E1: are wrong numbers dropped more often than other numbers?
  e2_table.py               E2: the measures, and a quick look at the four cells
  stats.py                  E2: the tables, with bootstrap intervals and permutation tests
  pipeline_table.py         E3: each marked error through both stages, and the score
  pipeline_extractors_table.py   E3 with three extractors, and one model in every role
  error_analysis.py         which errors are lost: sentence shape, search results, overlap of the verifiers

annotation/                 the guide (README.md), one folder per annotator, a second annotation (gemini/), exported labels
results/
  responses/                the 300 generated responses, as the models wrote them
  claims/veriscore/         the claims of VeriScore's extractor and a record of the run (README.md)
  claims/<generator>/       the claims of each generator as the extractor
  alignment/                span statuses, claim labels, and the pairs that were decided by reading (review.jsonl)
  alignment/checks/         the two checks by independent judges: items, instructions, answers, and the key
  evidence/                 the saved search results
  verdicts/                 noevidence/, evidence/, and veriscore/: one line per claim and verifier
  verdicts/claims_<generator>/   the same for the claims of a generator as the extractor
  tables/                   e1_*.md, e2_*.md, e3_*.md, error_analysis.md

report/                     the draft of the final report: main.tex (ACL format), custom.bib, main.pdf

data/                       not in git; rebuilt by scripts/prepare_fava.py
logs/                       not in git
private/                    not in git; course handouts, the proposal, personal notes
```

## Running each step

Nothing has to be rerun: the outputs of the finished steps are in `results/`. Every script's docstring describes its input, output, and method. Scripts are run from the repository root.

| Step | Command | Needs |
|---|---|---|
| Prepare FAVA | `python scripts/prepare_fava.py` | Any machine; writes `data/` |
| Generate responses | `python src/generate.py --generator qwen3-8b` (about 100 minutes) and `--generator llama-3.1-8b-instruct` (about 55 minutes) | Apple Silicon Mac with about 20 GB of free memory; `pip install mlx-lm==0.32.2` |
| Extract claims | `python src/extract.py --backend peft --source fava`, then `--source new --ranks 1-35` (about 4 hours) | NVIDIA GPU; setup in `results/claims/veriscore/README.md` |
| Extract claims with a generator | `python src/extract_mlx.py --extractor qwen3-8b` (about 80 minutes) and `--extractor llama-3.1-8b-instruct` (about 155 minutes) | Apple Silicon Mac with `mlx-lm==0.32.2`; a clone of VeriScore next to this repository |
| Annotate | `python scripts/annotate.py check --annotator NAME` | Any machine; see `annotation/README.md` |
| Align | `python src/align.py`, with `--source fava`, and with `--extractor NAME` for a generator as the extractor | Any machine |
| Check the alignment | `python scripts/check_alignment.py score`, and with `--round 2` | Any machine |
| Retrieve evidence | `python src/retrieve.py`, and with `--extractor qwen3-8b` | A Serper key in `.env` (copy `.env.example`); one credit per search |
| Verify | `python src/verify.py --verifier qwen3-8b` and `--verifier llama-3.1-8b-instruct`, each also with `--evidence`, and with `--extractor NAME` for the claims of a generator as the extractor | Apple Silicon Mac with `mlx-lm==0.32.2`; 5 to 12 minutes per verifier without evidence, 20 to 50 minutes with evidence |
| VeriScore verifier | `python src/verify_veriscore.py` | NVIDIA GPU, same setup as extraction; about 13 seconds per claim on a 12 GB laptop GPU |

The table scripts print Markdown. Each file in `results/tables/` is the output of one command:

| Table | Command |
|---|---|
| `e1_fava.md`, `e1_new.md` | `python src/e1_table.py --source fava`, `--source new` |
| `e1_extractors.md` | `python src/extractor_table.py` |
| `e1_retention.md` | `python src/retention_table.py` |
| `e2_stats.md`, `e2_stats_strict.md`, `e2_stats_without_gemini.md` | `python src/stats.py`, with `--strict`, with `--without gemini` (a few minutes each) |
| `e3_pipeline.md` | `python src/pipeline_table.py` |
| `e3_extractors.md` | `python src/pipeline_extractors_table.py` |
| `error_analysis.md` | `python src/error_analysis.py` |

## Team and status

The roles follow the proposal. They were assigned at random on Nov 20. All three of us annotated.

| Role | Who | Work |
|---|---|---|
| **A** | cheng | Data, extraction, decomposition analysis (E1) |
| **B** | xinqi | Verification experiments (E2) |
| **C** | victor | Annotation coordination, metrics, statistics |

As of Dec 5, the experiments of the proposal are done: E1 on FAVA and on our responses, E1 with three extractors, E2 without and with evidence, the VeriScore verifier baseline, E3 with three extractors, and the error analysis. The source-span checker and the self-correction experiment, the proposal's stretch goals, are not planned.

Remaining:

- [ ] Slides by Dec 6; presentation on Dec 7 or 9
- [ ] Reviews of two presentations by Dec 11 (individual)
- [ ] Final report in ACL format, 10 pages for a team of three, with the Team ID after the author list and a link to this repository. The draft is in `report/` (`latexmk -pdf main.tex`); the names, e-mail addresses, and the Division of Work are still to be filled in
- [ ] Repository made public; report submitted to OpenReview and Canvas by Dec 16

## Acknowledgments

Built on [FAVA](https://huggingface.co/datasets/fava-uw/fava-data) (Mishra et al., 2024) and [VeriScore](https://github.com/Yixiao-Song/VeriScore) (Song et al., 2024).

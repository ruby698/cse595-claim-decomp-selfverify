# Claim Decomposition and Self-Verification for Long-Form Factuality Checking

CSE 595 (Fall 2026) final project, Team 15.

Factuality metrics such as FActScore and VeriScore split a response into claims and verify each claim. We test two ways this pipeline can overstate factuality:

1. **Decomposition.** When a response contains a known error, does the claim extractor keep it, drop it, or rewrite it into a correct statement? Is wrong information dropped more often than correct information? Does this change when the extractor is the model that wrote the response?
2. **Self-verification.** Does a model miss more errors when it verifies its own responses than when it verifies another model's? Does retrieved evidence close the gap?

## Experiments

| | Data | Models | Main measurement |
|---|---|---|---|
| **E1 Decomposition** | FAVA human error spans | VeriScore extractor; later each generator as its own extractor | Share of error spans kept / dropped / silently corrected; retention of wrong vs. correct assertions |
| **E2 Self-verification** | New responses to FAVA prompts, annotated by us in FAVA format | Llama-3.1-8B-Instruct and Qwen3-8B as generators and verifiers; VeriScore verifier as external baseline | Miss rate on false claims and false-alarm rate on true claims, self vs. cross, with and without evidence |

E2 is a 2x2 cross: each model verifies claims from its own responses and from the other model's, on the same human-labelled claims. The self effect is the diagonal contrast, which cancels "this generator makes harder errors" and "this verifier is lenient overall".

## Getting started

```bash
python -m venv .venv && source .venv/bin/activate
python scripts/prepare_fava.py          # standard library only; writes data/processed/
pip install -r requirements.txt         # on the GPU node
cp .env.example .env                    # then fill in HF_TOKEN and SERPER_KEY_PRIVATE
```

Each member also needs:

- Access to the gated model `meta-llama/Llama-3.1-8B-Instruct` on Hugging Face (request it now; approval is not instant).
- A Great Lakes account with GPU access.
- A Serper key (the free tier is enough for the evidence condition on the annotated subset).

## Repository layout

```
scripts/prepare_fava.py   download FAVA, parse tags into spans, list unique prompts
data/                     git-ignored; rebuilt by scripts
requirements.txt
.env.example
```

Planned, added as the work lands:

```
src/generate.py           responses to the 150 FAVA prompts from both generators
src/extract.py            claim extraction (VeriScore extractor, generator-as-extractor)
src/align.py              map claims to error spans: kept / dropped / corrected
src/verify.py             self and cross verification, with and without evidence
src/stats.py              paired comparisons, bootstrap and permutation tests
annotation/               guidelines and our human labels (committed)
results/                  claims, verdicts, tables, figures
```

## What the FAVA file actually contains

Numbers from `scripts/prepare_fava.py` on `fava-uw/fava-data/annotations.json`:

- 460 annotation records, but only **285 unique responses** (128 ChatGPT, 157 Llama-2-Chat). 142 responses were annotated by two or more people, and those annotations often disagree.
- **150 unique prompts**, which we reuse to generate new responses.
- 1,147 error spans; 581 carry a correction (`<mark>`), which lets us detect a silently corrected claim by string match.
- **246 spans (21%) have a boundary that cuts through a word.** These need repair or exclusion before alignment.
- In 37 records the `output` field is a different response than the annotated text. Always use the text rebuilt from `annotated`.
- The Llama subset does not say whether a response came from the 7B or the 70B model, and `gpt-3.5-turbo-0301` is retired, so FAVA cannot support a strict same-model experiment. That is why E2 uses newly generated responses.

## Plan

Roles follow the proposal: **A** data, generation, extraction, decomposition analysis; **B** verification experiments; **C** annotation, metrics, statistics.

### Phase 0: unblock (Nov 12-15)

- [ ] All: request Llama-3.1 access, confirm Great Lakes GPU access, get a Serper key
- [x] A: FAVA download and span parsing (`scripts/prepare_fava.py`)
- [ ] A: decide how to merge multiple annotations per response and how to treat misaligned spans
- [ ] A: generate responses to the 150 prompts with both models (300 total, about 200 words each, fixed decoding settings saved with the output, Qwen3 thinking mode off)
- [ ] A: smoke-test the VeriScore open-source extractor on 20 FAVA responses
- [ ] B: verifier prompt and output parser; run on the same 20 responses and check that the 8B verifiers flag a reasonable share of known errors
- [ ] C: annotation guidelines in FAVA tag format; draw the annotation sample (35 random prompts, both models' responses, 70 responses)

### Phase 1: annotate and build (Nov 16-22)

- [ ] All: annotate the 70 responses; 14 of them double-annotated
- [ ] C: agreement on the double-annotated set, adjudication, final labels
- [ ] A: extract claims for all unique FAVA responses; align claims to error spans
- [ ] A, C: mark correct assertions in about 40 FAVA responses, to compare retention of wrong vs. correct information
- [ ] B: map claims of the new responses to human labels; run self and cross verification without evidence

### Phase 2: main experiments (Nov 23 - Dec 2)

- [ ] B: full grid of 2 generators x 3 verifiers (Llama, Qwen, VeriScore verifier) x evidence on/off
- [ ] A: generator-as-extractor arm on the new responses; E1 tables
- [ ] C: self vs. cross difference with response-level bootstrap intervals and a permutation test; breakdown by error type
- [ ] All: error analysis on missed and silently corrected errors
- [ ] Results frozen on Dec 2

### Phase 3: present and write (Dec 3-16)

- [ ] Slides by Dec 6; presentation on Dec 7 or 9
- [ ] Final report in ACL final format, 10 pages for a team of three, with Team ID after the author list and a link to this repository
- [ ] Submit to OpenReview (camera-ready) and Canvas by Dec 16

### Scope

- **Must:** E1 on FAVA with the VeriScore extractor; E2 2x2 without evidence; paired statistics.
- **Should:** evidence condition; wrong vs. correct retention; VeriScore verifier baseline; generator-as-extractor.
- **Stretch:** source-span checker; self-correction experiment.

### Risks

- **Floor effect.** Small verifiers may label nearly everything "supported", hiding any self vs. cross difference. The Phase 0 check on 20 responses decides whether to add a reasoning step to the verifier prompt.
- **Annotation is the critical path.** E2 has no ground truth until the 70 responses are labelled, so generation must finish by Nov 15.
- **Sample size.** About 70 responses give roughly 180 error spans, close to the minimum for the main comparison. Pool both generators for the main test.
- **Retired defaults.** VeriScore defaults to OpenAI models that are no longer served. Use the fine-tuned open-source extractor and verifier (`SYX/mistral_based_claim_extractor`, `SYX/llama3_based_claim_verifier`).
- **Family overlap.** The VeriScore verifier is a fine-tuned Llama-3, so it is not a neutral judge of Llama-3.1 responses. Report it as a baseline, not as ground truth.

## Course deadlines

| Date | Item |
|---|---|
| Nov 16 | Reviews of two proposals (individual, on OpenReview) |
| Dec 7 and 9 | In-class presentations |
| Dec 11 | Reviews of two presentations (individual) |
| Dec 16 | Final report on OpenReview and Canvas |

## Acknowledgments

Built on [FAVA](https://huggingface.co/datasets/fava-uw/fava-data) (Mishra et al., 2024) and [VeriScore](https://github.com/Yixiao-Song/VeriScore) (Song et al., 2024).

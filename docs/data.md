# Data and method

What the experiments in `docs/results.md` are run on, in the order of the pipeline: responses, claims, marked errors, the match between claims and errors, search results, verdicts, and statistics.

| Step | Files | Size |
|---|---|---|
| FAVA's responses with marked errors | `data/processed/` (rebuilt by `scripts/prepare_fava.py`) | 285 responses, 889 usable error spans |
| Our responses | `results/responses/` | 150 per generator; 70 are annotated |
| Claims | `results/claims/<extractor>/` | 7,607 for FAVA; 2,898, 4,166, and 2,584 for our 70 responses |
| Marked errors in our responses | `annotation/` | 1,252 spans |
| Claims matched to errors | `results/alignment/` | one status per span, one label per claim |
| Search results | `results/evidence/serper.jsonl` | 4,809 searches |
| Verdicts | `results/verdicts/` | 5 verifier settings on the 2,898 claims of VeriScore's extractor; 6 on the claims of the generators as extractors |

## 1. FAVA

Numbers from `scripts/prepare_fava.py` on `fava-uw/fava-data/annotations.json`:

- 460 annotation records, but only **285 unique responses** (128 ChatGPT, 157 Llama-2-Chat). 142 responses were annotated by two or more people, and those annotations often disagree.
- **150 unique prompts**, which we reuse to generate new responses.
- 1,147 error spans in six types: `entity`, `relation`, `contradictory`, `invented`, `subjective`, `unverifiable`. 581 carry a correction (`<mark>`), which lets us detect a silently corrected claim by string match.
- **246 spans (21%) have a boundary that cuts through a word.** The intended text cannot be recovered reliably, so the alignment leaves such spans out.
- In 37 records the `output` field is a different response than the annotated text. We use the text rebuilt from `annotated`.
- The Llama subset does not say whether a response came from the 7B or the 70B model, and `gpt-3.5-turbo-0301` is retired. FAVA's generators therefore cannot be run as verifiers of their own text, which is why the verification experiment uses newly generated responses.

## 2. Our responses

`results/responses/qwen3-8b.jsonl` and `results/responses/llama-3.1-8b-instruct.jsonl` hold one response per FAVA prompt (150 each), generated on Nov 13. Every line also stores the settings, the rendered prompt, the seed, and the model revision.

- **Prompts go in verbatim,** with no system prompt and no length or format instruction, so the responses are comparable to FAVA's originals.
- **Weights:** full-precision bf16 MLX conversions, `mlx-community/Qwen3-8B-bf16` and `mlx-community/Meta-Llama-3.1-8B-Instruct-bf16`. A verifier loads the same weights that wrote the responses.
- **Sampling:** each developer's recommended values. Llama 3.1: temperature 0.6, top-p 0.9. Qwen3 with thinking mode off: temperature 0.7, top-p 0.8, top-k 20.
- **Length cap:** 2,048 tokens. `finish_reason` is `length` when a response hit the cap.

| | Median words | 10th-90th percentile | Hit the cap | Markdown |
|---|---|---|---|---|
| Qwen3-8B | 478 | 122-756 | 1 | headings in 121, lists in 135, tables in 29 |
| Llama-3.1-8B | 280 | 24-494 | 3 | headings in 4, lists in 93, no tables |
| FAVA Llama-2-Chat (157) | 304 | 111-471 | | plain text |
| FAVA ChatGPT (128) | 168 | 56-288 | | plain text |

- **127 of the 150 prompts are usable for annotation:** both models gave a complete response of at least 50 words. `annotation/sample.jsonl` holds them in a fixed random order, and the first N are a random sample for any N.
- **The experiments use the first 35 prompts,** which gives 70 responses.
- **The responses contain Markdown, and we keep it.** Annotation and claim extraction use the raw output, as prior work does. FAVA's released text has no line breaks.

## 3. Claims

**VeriScore's fine-tuned extractor** (`SYX/mistral_based_claim_extractor`), run on Nov 18-19 with `src/extract.py`:

| | Responses | Sentences | Claims |
|---|---:|---:|---:|
| FAVA, all unique responses | 285 | 3,660 | 7,607 |
| Ours, both models' responses to the first 35 prompts | 70 | 1,416 | 2,898 |

`results/claims/veriscore/README.md` records the command, the versions, the checks we made, and one difference from VeriScore's own setup: the model was loaded with Transformers and PEFT instead of Unsloth.

- **A claim does not always come from the sentence it is listed under,** because the model sees the whole response. Claims are matched against the whole response, not by sentence index.
- **Claims can add or change details.** "Over the next year" became "in 1940".
- **VeriScore splits sentences with spaCy,** which often returns a heading with all its list items as one sentence. `docs/results.md`, section 1.3, shows what the extractor does with such blocks.

**Each generator as the extractor** (`src/extract_mlx.py`, Dec 5), for the same 70 responses and the same sentences. This is the path VeriScore takes for a model that is not fine-tuned for extraction: its system message, its few-shot prompt, temperature 0.

- **Llama wrote 4,166 claims and Qwen 2,584.**
- **The clean-up of the answers is stricter than VeriScore's,** which takes every line of an answer as a claim. Qwen always answered with a list of claims. Llama did not in 6% of its answers on its own responses and 15% on Qwen's: it repeated the prompt first, wrote an introduction, or went on after the list. We take the first run of list lines; the script's docstring gives the rule, and `outputs` keeps every answer as the model wrote it.

## 4. Annotation of our responses

All 70 responses are annotated, in FAVA's tag format and against the facts as of the end of 2023 (`annotation/README.md`).

| Folder | Files | Error spans |
|---|---:|---:|
| `annotation/cheng/` | 32 | 287 |
| `annotation/xinqi/` | 30 | 308 |
| `annotation/victor/` | 32 | 227 |
| `annotation/gemini/` | 26 | 430 |

- **`annotation/gemini/main/` is a second annotation of victor's 26 main-round files, made with Gemini.** Of victor's 150 spans in these files, 143 overlap one of its spans.
- **38 responses have two or three annotations.** A claim counts as false if it states an error that any of them marked. E2 is also reported without Gemini's spans (`results/tables/e2_stats_without_gemini.md`).
- We did not measure agreement between annotators.

## 5. Matching claims to marked errors

`src/align.py` decides which claims state which marked errors. Its docstring gives the rules and the conventions. The result is a status for each span (kept, corrected, or dropped: `<source>_spans.jsonl`) and a label for each claim (false if it states a marked error: `<source>_claims.jsonl`), where the source is `fava`, `new` for our responses with VeriScore's extractor, or `new_<generator>` for our responses with a generator as the extractor.

- **Our responses:** 2,898 claims of VeriScore's extractor, of which 863 are false and 2,035 true.
- **FAVA:** 889 of the 1,147 spans are used. 258 are left out: 220 with a boundary inside a word or a number, 15 with a tag outside the six error types, 14 without a letter or digit, and 9 `entity` spans without a content word.
- **Word rules settle most pairs. The others were decided by reading** and are recorded in `results/alignment/review.jsonl` with who decided. For VeriScore's extractor these are 1,792 pairs: Claude for 1,727, and the joint answer of the two judges below for 65. For the two generators as extractors they are 1,148 pairs, all read by Claude.

The alignment was checked by two independent judges, Codex and Gemini (`scripts/check_alignment.py`; the items, the instructions, and the answers are in `results/alignment/checks/`). Each judge listed, for 140 sampled spans, the claims that state the marked error.

| | Alignment and Codex | Alignment and Gemini | Codex and Gemini |
|---|---:|---:|---:|
| Round 1: agree on kept or dropped | 125 of 140 | 127 of 140 | 132 of 140 |
| Round 2, on 140 other spans | 131 of 140 | 133 of 140 | 136 of 140 |

- **After round 1 the alignment was revised.** Most disagreements were spans called dropped although a claim stated the error somewhere else in the response. More pairs are now raised for review, and the judges' joint answers were adopted for the sampled spans.
- **In round 2 both judges disagreed with the alignment on 6 spans:** 5 that it called kept, 4 of them in FAVA, and 1 that it called dropped.
- **FAVA's list items were then read.** In 3 of those 4 FAVA spans the marked passage is an item of a list (a person in a list of a school's alumni), and the claim only says who the person is. FAVA's text has no line breaks, so the word rules cannot see a list. Claude read all 113 FAVA spans that start a list item and that the rules called kept, and moved 31 of them to dropped. The other 3 spans, 1 in FAVA and 2 in our responses, were left as they were.
- **The claim labels hold up on the round 2 sample.** Of the claims that both judges list for a sampled span, 97 of 99 in our responses and 87 of 89 in FAVA are labelled false.
- **The generators' claims were aligned with the same rules and conventions.** In a sample of 40 spans kept and 25 spans dropped by the rules alone, for each generator, one kept and one dropped span was wrong. Both wrongly dropped spans were a list item or a table cell whose claim has the item's words but no other word of its line. Every such pair was then read for all three extractors, which moved 6 spans of VeriScore's extractor, 2 of Llama's, and 4 of Qwen's from dropped to kept.

## 6. Search results

`src/retrieve.py` follows VeriScore: the claim text is the Google query, sent through Serper, and the evidence is the title, link, and snippet of the first ten results. The searches are saved in `results/evidence/serper.jsonl`, one line per distinct claim text, and are not repeated: a search costs one Serper credit and its results change over time.

| Claims of | Distinct claims | Searches | Made on |
|---|---:|---:|---|
| VeriScore's extractor | 2,879 | 2,879 | Dec 4 and 5, 2026 |
| Qwen3-8B as the extractor | 2,572 | 1,930; the other 642 claims have the text of a claim above | Dec 5, 2026 |
| Llama-3.1-8B as the extractor | 4,143 | none; 1,260 claims have the text of a claim above | |

For 11 claims of VeriScore's extractor and 11 of Qwen's the search returned no result; a verifier with evidence is told so and judges the claim without results.

## 7. Verifiers

| Verifier | Reads | Script |
|---|---|---|
| Llama-3.1-8B-Instruct and Qwen3-8B, no evidence | The claim | `src/verify.py` |
| Llama-3.1-8B-Instruct and Qwen3-8B, evidence | The search results and the claim | `src/verify.py --evidence` |
| VeriScore's fine-tuned verifier (`SYX/llama3_based_claim_verifier`) | The search results and the claim, in VeriScore's prompt | `src/verify_veriscore.py` |

- **A generator as the verifier sees one claim at a time,** with no response and no prompt, and answers True or False. It is not sampled: the script reads the log-probabilities of the two answer words, and their difference is the score behind the AUROC.
- **VeriScore's verifier is run with sampling turned off.** It is a fine-tuned Llama-3, so it is a baseline and not a neutral judge of Llama-3.1 responses.
- **VeriScore's defaults are retired OpenAI models.** We use its fine-tuned open-source extractor and verifier.

## 8. Statistics

- **The prompt is the unit.** The claims of one prompt are not independent, so intervals are 95% percentile bootstrap intervals over prompts (10,000 resamples, seed 595) and tests are permutation tests over prompts (10,000 permutations). The tables `e1_fava.md`, `e1_new.md`, and `e1_retention.md` resample responses.
- **The self effect is a diagonal contrast** of the 2x2 of verifier and generator: the mean of the two self cells minus the mean of the two cross cells.
- **A span counts once per annotator.** Where the tables merge overlapping spans of different annotators into one error, they say so.

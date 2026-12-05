# Results

The project audits one design of factuality metric, VeriScore's: an extractor splits a response into claims, a verifier judges each claim, and the score is the share of claims judged true. A factual error that an annotator marked in the response should leave this pipeline as a claim that is judged false. The three parts below follow a marked error through the pipeline:

1. **Extraction (E1).** Does a claim still state the error?
2. **Verification (E2).** Does the verifier call that claim false, and does it do worse on claims from its own responses?
3. **Both stages (E3).** How many marked errors does the whole pipeline catch, and which stage loses the others?

`docs/data.md` describes the data, the annotation, and how claims were matched to marked errors. Every number here comes from a file in `results/tables/`, named in each section. Shares are in percent. An interval is a 95% bootstrap interval over prompts (over responses in `e1_fava.md`, `e1_new.md`, and `e1_retention.md`), and a p-value is from a permutation test over prompts.

## Summary

| Question | Answer |
|---|---|
| How many marked errors does extraction lose? | With VeriScore's extractor, 24.3% [15.9, 31.9] in our responses and 16.2% [12.1, 20.7] in FAVA's. None is rewritten into a correct statement. |
| Does it depend on the extractor? | Yes. With Llama-3.1-8B or Qwen3-8B as the extractor, by VeriScore's prompt, 5.8% and 10.0% are lost. |
| Which errors are lost? | Those in Markdown blocks. VeriScore's extractor drops 7.1% of the errors in sentences of one line and 37.9% in blocks of four or more lines. |
| Does a verifier miss more errors in its own responses? | No. Self minus cross in the miss rate is -1.2 points [-6.9, +5.5] without evidence and -0.7 [-3.8, +3.0] with it. The same holds for the extractor: +1.8 [-1.6, +4.8]. |
| Does evidence help? | It lowers false alarms by 6.7 points [4.1, 9.9]. It does not lower the miss rate reliably, and not at all where the search results repeat the claim's wrong detail. |
| How many marked errors does the whole pipeline catch? | 36% to 57% with a generator as the verifier, 61% to 67% with VeriScore's verifier. Of the errors that are not caught, 28% to 70% were already lost in extraction. |

## 1. Extraction (E1)

A marked error is **kept** if at least one claim states it, **corrected** if a claim states the corrected fact in its place, and **dropped** otherwise.

### 1.1 VeriScore's extractor

From `e1_fava.md` and `e1_new.md`.

| | Error spans | Kept | Corrected | Dropped |
|---|---:|---:|---:|---:|
| FAVA's responses | 889 | 83.8 | 0.0 | 16.2 [12.1, 20.7] |
| Our responses | 1,252 | 75.7 | 0.0 | 24.3 [17.1, 31.3] |

- **No error was silently corrected** in either data set. The extractor does not repair what it reads.
- **On FAVA, opinions are dropped most often:** 40.4% of `subjective` spans and 25.6% of `contradictory` spans, against 7.3% of `entity` and 3.5% of `invented` spans. The extractor is built to leave out what cannot be verified.
- **Our responses lose more errors than FAVA's,** 24.3% against 16.2%, and the intervals overlap. By generator: 17.5% [4.7, 33.6] for Llama-3.1 and 27.4% [20.1, 34.6] for Qwen3. Section 1.3 traces the difference to Markdown.
- The count for our responses takes every annotator's spans. Counting an error once where spans of different annotators overlap gives 25.5% [17.4, 32.9]; for FAVA it gives 15.3% [11.5, 19.5].

### 1.2 The extractor matters

From `e1_extractors.md`: the same 1,252 error spans in our responses, with each generator as the extractor in place of VeriScore's fine-tuned model. All three extractors were given the same sentences.

| Extractor | Claims | Dropped, all spans | In Llama's responses | In Qwen's responses |
|---|---:|---:|---:|---:|
| VeriScore's fine-tuned extractor | 2,898 | 24.3 [15.9, 31.9] | 17.5 | 27.4 |
| Llama-3.1-8B with VeriScore's prompt | 4,166 | 5.8 [3.8, 7.8] | 7.5 (self) | 5.0 (cross) |
| Qwen3-8B with VeriScore's prompt | 2,584 | 10.0 [6.8, 14.5] | 9.3 (cross) | 10.3 (self) |

- **Both generators drop far fewer marked errors than VeriScore's extractor:** Llama 18.5 points fewer [11.1, 25.0], Qwen 14.3 points fewer [6.9, 20.5]. Qwen does so with fewer claims than VeriScore's extractor, so the gain is not only from writing more claims.
- **We find no self effect in extraction.** A generator drops about as many errors from its own responses as from the other's: self minus cross is +1.8 points [-1.6, +4.8].
- **The three extractors drop different errors.** Of the 304 spans that VeriScore's extractor drops, at least one generator keeps 282. Only 22 spans (1.8%) are dropped by all three.
- **The difference does not rest on the reading** of the pairs that the word rules could not settle. By the rules alone, VeriScore's extractor drops 37.4% of the spans under the strict rule and 15.9% under the lenient one; Llama 16.3% and 3.9%; Qwen 21.4% and 7.4%.
- **Llama does not always keep to the answer format.** In 6% of its answers on its own responses and 15% on Qwen's it repeated the prompt, wrote an introduction, or went on after the list (`docs/data.md`).

### 1.3 Which errors are lost: Markdown blocks

From `error_analysis.md`, tables 1 to 3. VeriScore splits a response into sentences with spaCy and asks the extractor for the claims of one sentence at a time. spaCy often returns a Markdown block, a heading with its list items or the rows of a table, as one sentence of several lines.

| The error stands in a sentence of | Error spans | Dropped, VeriScore's extractor | Dropped, Llama | Dropped, Qwen |
|---|---:|---:|---:|---:|
| 1 line | 437 | 7.1 [3.2, 12.3] | 4.8 [1.7, 9.2] | 7.6 [5.2, 10.0] |
| 2 or 3 lines | 182 | 18.1 [9.3, 28.8] | 8.8 [2.8, 15.5] | 12.6 [5.4, 21.6] |
| 4 or more lines | 633 | 37.9 [27.3, 45.4] | 5.7 [2.6, 7.8] | 10.9 [4.9, 19.4] |

- **On ordinary sentences the three extractors are alike.** In sentences of one line VeriScore's extractor drops 7.1% of the marked errors, between Llama's 4.8% and Qwen's 7.6%. This matches FAVA's plain text, where it drops 7.3% of the `entity` spans.
- **VeriScore's extractor loses the errors in Markdown blocks.** 273 of the 304 spans that it drops (90%) stand in a sentence of more than one line. In blocks of four or more lines it drops 37.9% of the errors; the two generators, given the same blocks, drop 5.7% and 10.9%.
- **It writes claims for the block but not for every line.** Only 20 of those 273 spans stand in a block that got no claim at all. For blocks of four or more lines VeriScore's extractor and Qwen write the same number of claims (770 and 767), and VeriScore's extractor still drops more than three times as many errors.
- **This explains most of the difference between the generators.** 77% of the error spans in Qwen's responses stand in a sentence of several lines, against 40% in Llama's. Within such sentences the extractor drops 32.6% and 37.3%; within sentences of one line, 10.6% and 4.2%.
- **By layout:** the extractor drops 32.3% of the errors in list items, 22.2% in table rows, 23.7% in headings, and 11.5% in paragraphs.

Three blocks from Qwen's responses, with what VeriScore's extractor wrote for them:

| Response | The block | The marked error | VeriScore's extractor | The generators as extractors |
|---|---|---|---|---|
| `qwen3-8b-9dc3e7a937` | Hakone National Park: `Location`, `Features` (three items), `Established: 1934` | `1934` (the park dates from 1936) | Six claims on the location and the features, none on the year | Both: "Hakone National Park was established in 1934." |
| `qwen3-8b-5d02f04810` | The European Council: `Role`, `Responsibilities` (two items), `Composition: ... meeting twice a year` | `twice a year` (at least four times) | Three claims on the role and the responsibilities, none on the meetings | Both: "The European Council meets twice a year." |
| `qwen3-8b-c04f0b7337` | Hypermarcas, consumer goods: four product lines, each with three brand names | `Cif`, `Lava Jato`, and four more brand names | "Hypermarcas offers household and kitchen products.", one claim per product line and no brand | Llama: "Hypermarcas has a brand called Cif.", one claim per brand |

The extractor keeps the start of a block and its general statements, and leaves out the last fields and the listed names. Those are the places where our annotators marked most errors: dates, numbers, and names.

### 1.4 Is wrong information dropped more often than other information?

From `e1_retention.md`, for VeriScore's extractor. The comparison uses numbers (years, dates, counts, measurements), which a pattern finds in marked and in unmarked text alike. In our responses unmarked text was checked and found correct; in FAVA it is text in which no annotator marked an error.

| | Wrong numbers | Dropped | Unmarked numbers | Dropped | Difference, points |
|---|---:|---:|---:|---:|---:|
| FAVA's responses | 146 | 6.8 | 795 | 12.1 | -5.2 [-11.7, +1.2] |
| Our responses | 152 | 29.6 | 235 | 18.7 | +10.9 [-2.1, +22.2] |

- **We find no reliable difference.** On FAVA wrong numbers are dropped less often than unmarked ones, on our responses more often, and both intervals include zero.
- The comparison covers numbers only. Names and whole statements cannot be found by a pattern in unmarked text.

## 2. Verification (E2)

From `e2_stats.md`: the 2,898 claims of VeriScore's extractor for our 70 responses, 863 of them false. Each verifier answers True or False for one claim at a time, from its own knowledge or with up to ten Google results for the claim. **Miss rate** is the share of false claims called true; **false-alarm rate** is the share of true claims called false.

### 2.1 Self and cross

Each of the two generators verifies the claims from its own responses (self) and from the other's (cross).

| Condition | Verifier | Claims of | | Miss rate | False-alarm rate | AUROC |
|---|---|---|---|---:|---:|---:|
| No evidence | Llama | Llama | self | 45.8 | 18.5 | 0.780 |
| No evidence | Llama | Qwen | cross | 46.0 | 18.8 | 0.775 |
| No evidence | Qwen | Llama | cross | 65.8 | 10.3 | 0.782 |
| No evidence | Qwen | Qwen | self | 63.6 | 8.9 | 0.776 |
| Evidence | Llama | Llama | self | 53.6 | 7.7 | 0.815 |
| Evidence | Llama | Qwen | cross | 46.9 | 9.5 | 0.817 |
| Evidence | Qwen | Llama | cross | 59.2 | 6.3 | 0.825 |
| Evidence | Qwen | Qwen | self | 51.1 | 6.1 | 0.849 |

The self effect is the mean of the two self cells minus the mean of the two cross cells. This contrast cancels "this generator makes harder errors" and "this verifier is lenient overall".

| Contrast | Miss rate, points | 95% interval | p |
|---|---:|---:|---:|
| Self minus cross, no evidence | -1.2 | [-6.9, +5.5] | 0.73 |
| Self minus cross, evidence | -0.7 | [-3.8, +3.0] | 0.71 |
| Evidence minus no evidence, mean of the four cells | -2.6 | [-9.8, +4.9] | 0.52 |

- **We find no self effect.** A model does not miss more errors in its own claims than in the other model's, with or without evidence. The same holds with strict labels (`e2_stats_strict.md`: -1.6 and -1.7 points) and without the second annotation (`e2_stats_without_gemini.md`: +1.4 and +0.4 points); every interval includes zero.
- **The gap is not stable on fewer prompts.** On the first 25 prompts alone it was +7.3 points without evidence (p = 0.005); it did not hold when the last 10 prompts were added.
- **The verifiers differ far more than self and cross do.** Without evidence Qwen misses about 65% of the false claims and Llama about 46%; Llama raises about twice as many false alarms.

### 2.2 Evidence

- **Evidence lowers false alarms,** by 6.7 points [4.1, 9.9] on average (p = 0.0001). The AUROC rises by 0.048 [0.015, 0.085]; the permutation test gives p = 0.14 for it.
- **Its effect on the miss rate is not distinguishable from zero** (-2.6 points [-9.8, +4.9]). Qwen misses fewer false claims with evidence, about 55% against 65%. Llama does not: about 50% against 46%.
- **With evidence the two generators miss the same claims.** Of the false claims that Llama calls true with evidence, Qwen also calls 91% true (`error_analysis.md`, table 5).

### 2.3 VeriScore's verifier

VeriScore's fine-tuned verifier read the same claims and the same search results.

| Claims of | Miss rate | False-alarm rate |
|---|---:|---:|
| Llama | 29.2 [22.4, 37.2] | 19.8 [14.8, 25.6] |
| Qwen | 28.7 [21.9, 35.6] | 25.9 [19.3, 33.6] |

- **It misses fewer false claims and raises more false alarms.** The two generators with evidence miss 47% to 59% of the false claims and raise false alarms on 6% to 10% of the true ones.
- **It is not a neutral judge** of Llama-3.1 responses: it is a fine-tuned Llama-3. Its miss rates on the two generators' claims are the same (difference -0.5 points [-7.4, +6.3]).

### 2.4 Which false claims are missed

From `error_analysis.md`, tables 4 to 7.

- **A core of false claims passes every verifier.** 15.8% of the 863 false claims are called true by all five verifier settings, and 22.5% by all three settings with evidence. 18.8% are called false by all five.
- **Statements are missed more often than details by the generators, and less often by VeriScore's verifier.** With evidence Llama and Qwen miss 57.9% and 64.4% of the claims that state a whole marked statement, and 47.1% and 51.4% of those that state a wrong detail. VeriScore's verifier misses 27.0% and 37.5%.
- **Evidence does not help where the search results repeat the wrong detail.** The search query is the claim itself. For 246 false claims that state a short `entity` error we checked whether the wrong name, number, or date stands in the titles and snippets:

| Verifier | Miss rate, results repeat the wrong detail (160 claims) | Miss rate, results do not repeat it (86 claims) | Difference, points |
|---|---:|---:|---:|
| Llama, no evidence | 47.5 | 32.6 | +14.9 [-2.1, +28.7] |
| Qwen, no evidence | 61.9 | 57.0 | +4.9 [-13.2, +20.3] |
| Llama, evidence | 47.5 | 17.4 | +30.1 [+14.0, +42.7] |
| Qwen, evidence | 50.0 | 22.1 | +27.9 [+12.4, +40.3] |
| VeriScore's verifier, evidence | 41.9 | 12.8 | +29.1 [+11.3, +42.5] |

  Where the results do not repeat the detail, evidence lowers the miss rate by 15.1 points for Llama and 34.9 for Qwen. Where they repeat it, by 0.0 and 11.9. The differences between the two changes are +15.1 points [+2.1, +28.5] and +23.0 [+7.2, +40.1]. The two groups of claims are not equally hard without evidence either, so the comparison is between the changes, not between the rates.

Two claims as examples:

| Claim | The error | What the search returned | Verdicts |
|---|---|---|---|
| "Mexico has over 60 indigenous languages spoken by approximately 15 million people." (`qwen3-8b-685d30a3ce`) | `15 million`; 7.36 million people speak one | "The estimated 10 to 15 million indigenous people comprise over 60 and up to almost 300 different languages" | Called true by all three verifiers with evidence |
| "AIDAluna was launched in 2006." (`llama-3.1-8b-instruct-2ac1348122`) | `2006`; it was 2009 | "AIDAluna started her maiden voyage on 22 March 2009" | Called true by Qwen without evidence, false by all three with evidence |

## 3. Both stages together (E3)

From `e3_pipeline.md`. Each of the 1,252 marked error spans in our responses is followed through extraction by VeriScore's extractor, the only one whose claims were verified, and through verification. It is **lost in extraction** if no claim states it, **missed in verification** if the verifier calls every claim that states it true, and **caught** otherwise.

### 3.1 What becomes of a marked error

Each cell gives the share for Llama's responses and for Qwen's.

| Verifier | Lost in extraction | Missed in verification | Caught |
|---|---:|---:|---:|
| Llama, no evidence | 17.5 / 27.4 | 29.1 / 22.5 | 53.4 / 50.1 |
| Qwen, no evidence | 17.5 / 27.4 | 45.1 / 36.7 | 37.3 / 35.9 |
| Llama, evidence | 17.5 / 27.4 | 25.3 / 19.5 | 57.1 / 53.1 |
| Qwen, evidence | 17.5 / 27.4 | 28.1 / 22.6 | 54.4 / 49.9 |
| VeriScore's verifier, evidence | 17.5 / 27.4 | 15.8 / 11.6 | 66.7 / 61.0 |

- **With a generator as the verifier, the pipeline catches between a third and somewhat over half of the marked errors.** With VeriScore's verifier it catches 61% to 67%.
- **Both stages lose errors.** Of the errors that are not caught, 28.0% to 58.5% were already lost in extraction. The better the verifier, the more the extractor is the limit: with VeriScore's verifier it is 52.6% on Llama's responses and 70.3% on Qwen's.
- **No choice of verifier recovers them.** Counting an error as caught if any of the five verifier settings catches it gives 70.7% [63.5, 78.4]. 24.3% never reach a verifier, and 5.0% are stated in a claim that every setting calls true (`error_analysis.md`, table 8).

### 3.2 The reported score

| Verifier | Claims of | Annotated true | Called true | Reported minus annotated |
|---|---|---:|---:|---:|
| Llama, no evidence | Llama / Qwen | 75.1 / 66.4 | 72.6 / 69.3 | -2.5 / +3.0 |
| Qwen, no evidence | Llama / Qwen | 75.1 / 66.4 | 83.8 / 81.8 | +8.7 / +15.5 |
| Llama, evidence | Llama / Qwen | 75.1 / 66.4 | 82.7 / 75.8 | +7.6 / +9.5 |
| Qwen, evidence | Llama / Qwen | 75.1 / 66.4 | 85.1 / 79.5 | +10.0 / +13.2 |
| VeriScore's verifier, evidence | Llama / Qwen | 75.1 / 66.4 | 67.5 / 58.8 | -7.6 / -7.5 |

- **The reported score is off in both directions.** The generators as verifiers report 7.6 to 15.5 points more than the annotation, except Llama without evidence, which is within 3 points. VeriScore's verifier reports about 7.5 points less, because it raises more false alarms.
- **The pipeline narrows the gap between the two generators.** By the annotation Llama's claims are 8.7 points more often true than Qwen's. The generators as verifiers report a gap of 1.9 to 6.8 points; VeriScore's verifier reports 8.7.
- **The annotated score is itself too high.** It is computed over claims, and an error that was lost in extraction has no claim.

## 4. Limits

- **35 prompts.** The claims of one prompt are not independent, so the prompt is the unit of every interval and test, and the intervals are wide.
- **One pipeline design.** The extractors, the verifiers, and the search step are VeriScore's or follow its prompts. The results describe this design with these components, not every factuality metric.
- **Only the claims of VeriScore's extractor are verified.** E2 and E3 use them. The generators as extractors keep more of the errors as claims, but whether a pipeline built on their claims catches more errors was not measured.
- **A whole marked statement makes every claim from it false,** also a claim that states a true part of it. Where the annotator wrote a correction, a part that the correction leaves unchanged does not count. `python src/stats.py --strict` leaves out the claims whose only errors are `subjective` or `unverifiable`.
- **The alignment is partly a reading judgement.** The pairs that the word rules could not settle were decided by a language model and checked on two samples by two others (`docs/data.md`). The pairs that the rules settled were read only in samples.
- **Part of the annotation was made with a language model.** 26 of the 70 responses have a second annotation by Gemini, which marks more spans than the human annotators. `e2_stats_without_gemini.md` gives E2 without it.
- **The sentence shapes and the search-result check are observations, not experiments.** We did not rerun VeriScore's extractor on responses split line by line, and "the results repeat the wrong detail" is a match of words, not a reading of the pages.
- **The search results are from Dec 4 and 5, 2026,** while the annotation takes the facts as of the end of 2023.
- **The VeriScore verifier samples by default.** Its base model's generation settings are temperature 0.6 and top-p 0.9, so two runs can give different labels. `src/verify_veriscore.py` turns sampling off.

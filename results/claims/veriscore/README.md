# Claims from VeriScore's fine-tuned extractor

Produced on Nov 18-19, 2026 with `src/extract.py`.

| File | Content |
|---|---|
| `fava.jsonl` | The 285 unique FAVA responses |
| `new.jsonl` | 70 of our generated responses: both models' responses to the prompts at ranks 1-35 of `annotation/sample.jsonl` |
| `checks/fava-rerun-10.jsonl` | A second run of the first 10 FAVA responses, made on Nov 20 |
| `runtime-lock.txt` | Package versions of the environment that produced these files |

| | Responses | Sentences | Sentences without a claim | Claims, unique within each response | Responses without a claim | Inference time |
|---|---:|---:|---:|---:|---:|---:|
| `fava.jsonl` | 285 | 3,660 | 576 (15.7%) | 7,607 | 4 | 2.95 h |
| `new.jsonl` | 70 | 1,416 | 346 (24.4%) | 2,898 | 0 | 1.20 h |

## Fields

Each line is one response.

- `response_id`, `source` (`fava` or `new`), `generator`, `prompt`
- `response`: the source text, unchanged. FAVA span offsets refer to this text. 109 FAVA responses start with a space.
- `sentences`: VeriScore's spaCy sentences of the trimmed response.
- `claims`: one list per sentence, in the same order. An empty list means the model answered "No verifiable claim."
- `all_claims`: the claims of the response without repeats, in order of first occurrence. This is VeriScore's own list.
- `seconds`: inference time for the response.
- `extractor`: model name, loader, and package versions.

## How it was run

On Ubuntu under WSL, on an NVIDIA RTX 4080 Laptop GPU (12 GB), with the Hugging Face cache offline:

```bash
python src/extract.py --backend peft --model-dir <snapshot of SYX/mistral_based_claim_extractor> --source fava
python src/extract.py --backend peft --model-dir <snapshot of SYX/mistral_based_claim_extractor> --source new --ranks 1-35
```

- VeriScore source: commit `8714bca27b944b9659d6a966cdb92fb6fff8f72d`, which reports version 2.0.2. Its `claim_extractor.py` and `prompt/extraction_alpaca_template.txt` are used unchanged.
- Adapter: `SYX/mistral_based_claim_extractor`, revision `efa457363ba649914c782e56e784058fc7393301`.
- Base model: `unsloth/mistral-7b-instruct-v0.2-bnb-4bit`, revision `9cf6dddd08b225917c73e52aea042bdb40114905`.
- torch 2.7.1, transformers 4.55.4, peft 0.17.1, bitsandbytes 0.47.0, spaCy 3.8.18, en_core_web_sm 3.8.0.

**One difference from VeriScore's own setup.** VeriScore loads the model with Unsloth. Unsloth 2025.8.9 crashed WSL while loading the model, so `--backend peft` loads the same base model and adapter with Transformers and PEFT, in bfloat16, with the tokenizer from the adapter repository. Everything after loading is VeriScore's code: sentence splitting, the input with `<SOS>` and `<EOS>` around the current sentence, the generation call (at most 1,000 new tokens, no sampling), and the parsing of the output. We have not compared the output with a run that loads through Unsloth.

## Checks

Made on Nov 20 from the saved files, on a different machine.

- All response ids are present, in input order, with no duplicates.
- `response` equals the source text character for character, for all 355 responses.
- Splitting the responses again with the same spaCy versions gives the same sentences for all 355 responses.
- `claims` has one list per sentence, and `all_claims` equals VeriScore's ordered list without repeats.
- None of the 11,162 claims contains template text, sentence markers, or damaged characters. The longest claim has 36 words.
- Long inputs show no loss at the end: the share of sentences without a claim in the last quarter of a response is about the same for short and long responses.
- The rerun of 10 responses gives the same 75 sentences and 108 claims.

## How the extractor behaves

These are properties of the extractor, not errors of the run. They matter when claims are matched to error spans.

- **A claim does not always come from the marked sentence.** The model sees the whole response. In FAVA response `0b202f51ce`, the first sentence (12 words) has 26 claims that cover the whole response. Match claims against the whole response, not by sentence index.
- **Markdown blocks lose content.** spaCy often returns a heading with all its list items as one sentence. `new.jsonl` has 29 sentences of more than 80 words. They give one claim per 18 words; sentences of 10-40 words give one claim per 9 words. `docs/results.md`, section 1.3, measures what this does to the marked errors.
- **Claims can add or change details.** "Over the next year" became "in 1940", "four" became "4", and "$4.999." (a price followed by a list number) became "$4.99".
- **Six lines of a LaTeX matrix are stored as claims** in `qwen3-8b-0a2e741e91`, sentence index 13.
- **The four FAVA responses without a claim** are three refusals and one bare list of book titles.

#!/usr/bin/env python3
"""Extract claims with a generator as the extractor, by VeriScore's prompt (MLX, Apple Silicon).

    python src/extract_mlx.py --extractor qwen3-8b --limit 2     # smoke test
    python src/extract_mlx.py --extractor qwen3-8b --own         # the model's own 35 responses
    python src/extract_mlx.py --extractor qwen3-8b               # all 70 responses

Reads the responses and their sentence splits from
results/claims/veriscore/new.jsonl (the claims in that file are not read) and
writes results/claims/<extractor>/new.jsonl with the same fields, one line per
response. A response that is already in the output file is skipped.

This is the path VeriScore takes for a model that is not fine-tuned for
extraction (its GPT and Claude models), reproduced without its API client:

- the same system message and few-shot prompt (prompt/extraction_qa_template.txt
  of the VeriScore clone),
- the same snippet for each sentence: the question, the three sentences before
  it, the sentence between <SOS> and <EOS>, and the sentence after it,
- temperature 0 and at most 1,000 new tokens.

The clean-up of the model's answer is stricter than VeriScore's. VeriScore
takes "No verifiable claim." anywhere in the answer as no claim, and otherwise
every line of the answer as one claim. That fits a model that always answers
in the format of the prompt's examples, a list of lines that start with "- ".
Qwen does. Llama does not in about one answer in ten: it first repeats the
prompt (question, response, sentence, "Facts:"), or writes an introduction, or
goes on after the list with a remark or a new example of its own. So here:

- "No verifiable claim." anywhere in the answer means no claim (as VeriScore);
- an answer that starts by repeating the prompt is read from the line after
  its first "Facts:" line;
- the claims are the first run of lines that start with "- "; what stands
  before the run and everything after it is dropped.

`outputs` keeps what the model wrote for each sentence, so the clean-up can be
changed and applied again without the model:

    python src/extract_mlx.py --extractor qwen3-8b --clean-only

The sentences are those that VeriScore's spaCy split gave the fine-tuned
extractor, so the three extractors are compared on identical sentences.

The few-shot prompt is the same for every sentence, so the model reads it once
and its state is reused. --no-cache reads it every time. The two ways differ
in rounding, and greedy decoding turns that into a different answer for some
sentences (3 of 15 in a test), mostly a finer or coarser split of the same
facts.

Setup: mlx-lm as for src/generate.py, and a clone of
https://github.com/Yixiao-Song/VeriScore next to this repository. Each
extractor loads the weights that generated the responses.
"""
import argparse
import copy
import importlib.metadata
import json
import time
from pathlib import Path

EXTRACTORS = {
    "llama-3.1-8b-instruct": "mlx-community/Meta-Llama-3.1-8B-Instruct-bf16",
    "qwen3-8b": "mlx-community/Qwen3-8B-bf16",
}
SOURCE = Path("results/claims/veriscore/new.jsonl")
TEMPLATE = "prompt/extraction_qa_template.txt"
# VeriScore's system message for extraction by prompting (veriscore/claim_extractor.py).
SYSTEM = ("You are a helpful assistant who can extract verifiable atomic claims from a piece of text. "
          "Each atomic fact should be verifiable against reliable external world knowledge (e.g., via Wikipedia)")
MAX_TOKENS = 1000
NO_CLAIM = "No verifiable claim."
PROMPT_FIELDS = ("Question:", "Response:", "Sentence to be focused on:")   # an answer that starts so repeats the prompt


def read_jsonl(path):
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def snippet(question, sentences, index):
    """VeriScore's snippet for one sentence of an answer to a question."""
    before = " ".join(sentences[max(0, index - 3):index])
    marked = f"<SOS>{sentences[index].strip()}<EOS>"
    after = " ".join(sentences[index + 1:index + 2])
    return f"Question: {question.strip()}\nResponse: {before.strip()} {marked.strip()} {after.strip()}".strip()


def clean(output):
    """The claims of one sentence, from the model's answer (see the docstring of this file)."""
    if not output or NO_CLAIM in output:
        return []
    lines = [line.strip() for line in output.strip().split("\n")]
    if lines[0].startswith(PROMPT_FIELDS):
        if "Facts:" not in lines:
            return []
        lines = lines[lines.index("Facts:") + 1:]
    claims = []
    for line in lines:
        if line.startswith("- "):
            claims.append(line[2:].strip())
        elif claims:
            break
    return [claim for claim in claims if claim]


def clean_again(path):
    """Rewrite the claims of a finished output file from the answers saved in it."""
    rows = read_jsonl(path)
    before = sum(len(row["all_claims"]) for row in rows)
    for row in rows:
        row["claims"] = [clean(output) for output in row["outputs"]]
        row["all_claims"] = list(dict.fromkeys(claim for found in row["claims"] for claim in found))
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"{path}: {len(rows)} responses, {before} claims before, {sum(len(row['all_claims']) for row in rows)} now")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--extractor", required=True, choices=sorted(EXTRACTORS))
    parser.add_argument("--own", action="store_true", help="only the responses that this model generated")
    parser.add_argument("--limit", type=int, help="only the first N responses")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--no-cache", action="store_true", help="read the few-shot prompt again for every sentence")
    parser.add_argument("--clean-only", action="store_true",
                        help="apply the clean-up again to the answers in the output file; the model is not loaded")
    parser.add_argument("--veriscore-dir", type=Path, default=Path("../VeriScore"),
                        help="clone of the VeriScore repository; its prompt/ folder is used")
    args = parser.parse_args()

    out_path = args.out or Path("results/claims") / args.extractor / "new.jsonl"
    if args.clean_only:
        clean_again(out_path)
        return
    template = (args.veriscore_dir / TEMPLATE).read_text(encoding="utf-8")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    done = {row["response_id"] for row in read_jsonl(out_path)} if out_path.exists() else set()
    items = [item for item in read_jsonl(SOURCE) if not args.own or item["generator"] == args.extractor]
    todo = [item for item in items[: args.limit] if item["response_id"] not in done]
    print(f"{args.extractor}: {len(done)} done, {len(todo)} to extract -> {out_path}", flush=True)
    if not todo:
        return

    import mlx.core as mx
    from huggingface_hub import snapshot_download
    from mlx_lm import load, stream_generate
    from mlx_lm.models.cache import make_prompt_cache
    from mlx_lm.sample_utils import make_sampler

    repo = EXTRACTORS[args.extractor]
    local_path = snapshot_download(repo)
    model, tokenizer = load(local_path)
    sampler = make_sampler(temp=0.0)

    def tokens(text, sentence):
        # enable_thinking only affects Qwen3; other templates ignore it.
        prompt_text = tokenizer.apply_chat_template(
            [{"role": "system", "content": SYSTEM},
             {"role": "user", "content": template.format(snippet=text, sentence=sentence)}],
            add_generation_prompt=True, tokenize=False, enable_thinking=False,
        )
        return tokenizer.encode(prompt_text, add_special_tokens=False)

    # The tokens that every prompt starts with: found from two different prompts, less a margin.
    first, second = tokens("Question: a\nResponse: <SOS>b<EOS>", "b"), tokens("Question: c\nResponse: <SOS>d<EOS>", "d")
    shared = next(i for i, (x, y) in enumerate(zip(first, second)) if x != y) - 8
    prefix, prefix_cache = first[:shared], None
    if not args.no_cache:
        prefix_cache = make_prompt_cache(model)
        model(mx.array(prefix)[None], cache=prefix_cache)
        mx.eval([entry.state for entry in prefix_cache])

    run = {
        "model": args.extractor, "model_repo": repo, "model_revision": Path(local_path).name,
        "backend": "mlx", "prompt": TEMPLATE, "temp": 0.0, "max_tokens": MAX_TOKENS, "enable_thinking": False,
        **{name: importlib.metadata.version(name) for name in ("mlx", "mlx-lm")},
    }
    start = time.time()
    with out_path.open("a", encoding="utf-8") as handle:
        for count, item in enumerate(todo, 1):
            began = time.time()
            sentences, per_sentence, outputs, all_claims = item["sentences"], [], [], []
            for index, sentence in enumerate(sentences):
                ids = tokens(snippet(item["prompt"], sentences, index), sentence.strip())
                if prefix_cache is None:
                    prompt_ids, cache = ids, None
                else:
                    if ids[:shared] != prefix:
                        raise SystemExit(f"{item['response_id']}: sentence {index} does not start with the shared prompt")
                    prompt_ids, cache = ids[shared:], copy.deepcopy(prefix_cache)
                pieces = [piece.text for piece in stream_generate(
                    model, tokenizer, prompt_ids, max_tokens=MAX_TOKENS, sampler=sampler, prompt_cache=cache)]
                output = "".join(pieces).strip()
                found = clean(output)
                for claim in found:
                    if claim not in all_claims:
                        all_claims.append(claim)
                per_sentence.append(found)
                outputs.append(output)
            handle.write(json.dumps({
                **{key: item[key] for key in ("response_id", "source", "generator", "prompt", "response")},
                "sentences": sentences,
                "claims": per_sentence,
                "all_claims": all_claims,
                "outputs": outputs,
                "seconds": round(time.time() - began, 1),
                "extractor": run,
            }, ensure_ascii=False) + "\n")
            handle.flush()
            print(f"[{count}/{len(todo)}] {item['response_id']} {len(sentences)} sentences, {len(all_claims)} claims, "
                  f"{time.time() - began:.0f}s, elapsed {time.time() - start:.0f}s", flush=True)


if __name__ == "__main__":
    main()

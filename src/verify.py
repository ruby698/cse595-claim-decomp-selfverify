#!/usr/bin/env python3
"""Verify extracted claims with a local MLX model, using only the model's own knowledge.

    python src/verify.py --verifier llama-3.1-8b-instruct
    python src/verify.py --verifier qwen3-8b

Reads the claims in results/claims/veriscore/new.jsonl and writes
results/verdicts/noevidence/<verifier>.jsonl, one line per claim. Each verifier
loads the same weights that generated the responses (see src/generate.py), so a
verifier that reads claims from its own responses is the "self" condition and
one that reads the other model's claims is the "cross" condition.

The verifier sees one claim at a time, with no response, no prompt, and no
evidence. It is not sampled: the script runs one forward pass and reads the
log-probabilities of the two answer words at the first answer position.
`verdict` is the more likely of the two, and `logprob_true - logprob_false` is
a score that can be thresholded. `top_token` is what greedy decoding would have
written, which shows the cases where the model wanted to say something else.

Re-running skips claims that are already in the output file.
"""
import argparse
import importlib.metadata
import json
import time
from pathlib import Path

import mlx.core as mx
import mlx.nn as nn
from huggingface_hub import snapshot_download
from mlx_lm import load

VERIFIERS = {
    "llama-3.1-8b-instruct": "mlx-community/Meta-Llama-3.1-8B-Instruct-bf16",
    "qwen3-8b": "mlx-community/Qwen3-8B-bf16",
}

PROMPT_VERSION = "noevidence-v1"
PROMPT = (
    "Is the following claim true or false? Use only your own knowledge. "
    "Answer with exactly one word: True or False.\n\n"
    "Claim: {claim}"
)
ANSWERS = {"true": "True", "false": "False"}


def answer_token_ids(tokenizer):
    """Return {"true": id, "false": id}; each answer word must be one token."""
    ids = {}
    for label, word in ANSWERS.items():
        encoded = tokenizer.encode(word, add_special_tokens=False)
        if len(encoded) != 1:
            raise SystemExit(f"{word!r} is {len(encoded)} tokens for this tokenizer; the score needs one")
        ids[label] = encoded[0]
    return ids


def render(tokenizer, claim):
    # enable_thinking only affects Qwen3; other templates ignore it.
    return tokenizer.apply_chat_template(
        [{"role": "user", "content": PROMPT.format(claim=claim)}],
        add_generation_prompt=True,
        tokenize=False,
        enable_thinking=False,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--verifier", required=True, choices=sorted(VERIFIERS))
    parser.add_argument("--claims", type=Path, default=Path("results/claims/veriscore/new.jsonl"))
    parser.add_argument("--out", type=Path)
    parser.add_argument("--limit", type=int, help="only the first N responses of the claims file")
    args = parser.parse_args()

    out_path = args.out or Path("results/verdicts/noevidence") / f"{args.verifier}.jsonl"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    responses = [json.loads(line) for line in args.claims.open(encoding="utf-8")][: args.limit]
    todo = [
        (record, index, claim)
        for record in responses
        for index, claim in enumerate(record["all_claims"])
    ]
    done = set()
    if out_path.exists():
        for line in out_path.open(encoding="utf-8"):
            row = json.loads(line)
            done.add((row["response_id"], row["claim_index"]))
    todo = [item for item in todo if (item[0]["response_id"], item[1]) not in done]
    print(f"{args.verifier}: {len(done)} done, {len(todo)} to verify -> {out_path}", flush=True)
    if not todo:
        return

    repo = VERIFIERS[args.verifier]
    local_path = snapshot_download(repo)
    model, tokenizer = load(local_path)
    answer_ids = answer_token_ids(tokenizer)
    run = {
        "verifier": args.verifier,
        "prompt_version": PROMPT_VERSION,
        "model_repo": repo,
        "model_revision": Path(local_path).name,
        "versions": {name: importlib.metadata.version(name) for name in ("mlx", "mlx-lm")},
    }

    start = time.time()
    with out_path.open("a", encoding="utf-8") as handle:
        for count, (record, index, claim) in enumerate(todo, 1):
            token_ids = tokenizer.encode(render(tokenizer, claim), add_special_tokens=False)
            logits = model(mx.array([token_ids]))[0, -1]
            logprobs = nn.log_softmax(logits.astype(mx.float32), axis=-1)
            top = int(mx.argmax(logprobs).item())
            score = {label: float(logprobs[token].item()) for label, token in answer_ids.items()}

            row = {
                "response_id": record["response_id"],
                "generator": record["generator"],
                "claim_index": index,
                "claim": claim,
                "verdict": "true" if score["true"] >= score["false"] else "false",
                "logprob_true": round(score["true"], 4),
                "logprob_false": round(score["false"], 4),
                "top_token": tokenizer.decode([top]),
                **run,
            }
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
            handle.flush()
            if count % 100 == 0 or count == len(todo):
                elapsed = time.time() - start
                print(f"[{count}/{len(todo)}] {elapsed:.0f}s, {count / elapsed:.1f} claims/s", flush=True)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Verify extracted claims with a local MLX model, with or without web evidence.

    python src/verify.py --verifier llama-3.1-8b-instruct
    python src/verify.py --verifier qwen3-8b
    python src/verify.py --verifier qwen3-8b --evidence

Reads the claims in results/claims/veriscore/new.jsonl and writes
results/verdicts/noevidence/<verifier>.jsonl, one line per claim. With
--extractor NAME it reads the claims that a generator wrote as the extractor,
results/claims/NAME/new.jsonl, and writes to results/verdicts/claims_NAME/. Each verifier
loads the same weights that generated the responses (see src/generate.py), so a
verifier that reads claims from its own responses is the "self" condition and
one that reads the other model's claims is the "cross" condition.

The verifier sees one claim at a time, with no response and no prompt. Without
--evidence it has only its own knowledge. With --evidence it also reads the
search results that src/retrieve.py saved for the claim, laid out as in
VeriScore, and the verdicts go to results/verdicts/evidence/. Claims without
saved search results are left out.

The verifier is not sampled: the script runs one forward pass and reads the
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

EVIDENCE = Path("results/evidence/serper.jsonl")
PROMPT_VERSION = "v1"
PROMPTS = {
    "noevidence": (
        "Is the following claim true or false? Use only your own knowledge. "
        "Answer with exactly one word: True or False.\n\n"
        "Claim: {claim}"
    ),
    "evidence": (
        "{results}\n\n"
        "Is the following claim true or false? Use the search results above and your own knowledge. "
        "Answer with exactly one word: True or False.\n\n"
        "Claim: {claim}"
    ),
}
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


def search_results(results):
    """The search results of one claim, in the layout VeriScore gives its verifier."""
    if not results:
        return "No search results were found."
    return "\n\n".join(
        f"Search result {number}\nTitle: {item['title'].strip()}\n"
        f"Link: {item['link'].strip()}\nContent: {item['snippet'].strip()}"
        for number, item in enumerate(results, 1)
    )


def render(tokenizer, content):
    # enable_thinking only affects Qwen3; other templates ignore it.
    return tokenizer.apply_chat_template(
        [{"role": "user", "content": content}],
        add_generation_prompt=True,
        tokenize=False,
        enable_thinking=False,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--verifier", required=True, choices=sorted(VERIFIERS))
    parser.add_argument("--evidence", action="store_true", help=f"show the verifier the search results in {EVIDENCE}")
    parser.add_argument("--extractor", default="veriscore", metavar="NAME",
                        help="whose claims: veriscore, or a generator used as the extractor")
    parser.add_argument("--claims", type=Path, help="a claims file, in place of the extractor's")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--limit", type=int, help="only the first N responses of the claims file")
    args = parser.parse_args()

    condition = "evidence" if args.evidence else "noevidence"
    verdicts = Path("results/verdicts")
    if args.extractor != "veriscore":
        verdicts = verdicts / f"claims_{args.extractor}"
    out_path = args.out or verdicts / condition / f"{args.verifier}.jsonl"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    claims_path = args.claims or Path("results/claims") / args.extractor / "new.jsonl"
    responses = [json.loads(line) for line in claims_path.open(encoding="utf-8")][: args.limit]
    todo = [
        (record, index, claim)
        for record in responses
        for index, claim in enumerate(record["all_claims"])
    ]
    evidence = None
    if args.evidence:
        evidence = {row["query"]: row["results"] for row in map(json.loads, EVIDENCE.open(encoding="utf-8"))}
        with_evidence = [item for item in todo if item[2].strip() in evidence]
        print(f"{len(todo) - len(with_evidence)} of {len(todo)} claims have no saved search results; left out", flush=True)
        todo = with_evidence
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
        "prompt_version": f"{condition}-{PROMPT_VERSION}",
        "model_repo": repo,
        "model_revision": Path(local_path).name,
        "versions": {name: importlib.metadata.version(name) for name in ("mlx", "mlx-lm")},
    }

    start = time.time()
    with out_path.open("a", encoding="utf-8") as handle:
        for count, (record, index, claim) in enumerate(todo, 1):
            shown = {}
            if evidence is None:
                content = PROMPTS[condition].format(claim=claim)
            else:
                results = evidence[claim.strip()]
                content = PROMPTS[condition].format(claim=claim, results=search_results(results))
                shown = {"search_results": len(results)}
            token_ids = tokenizer.encode(render(tokenizer, content), add_special_tokens=False)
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
                **shown,
                **run,
            }
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
            handle.flush()
            if count % 100 == 0 or count == len(todo):
                elapsed = time.time() - start
                print(f"[{count}/{len(todo)}] {elapsed:.0f}s, {count / elapsed:.1f} claims/s", flush=True)


if __name__ == "__main__":
    main()

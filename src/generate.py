#!/usr/bin/env python3
"""Generate one response per FAVA prompt with a local MLX model.

    python src/generate.py --generator qwen3-8b
    python src/generate.py --generator llama-3.1-8b-instruct

Writes results/responses/<generator>.jsonl, one line per prompt. Every line
records the rendered prompt, the model revision, and all decoding settings, so
the same weights and settings can be reused when the model verifies its own
responses. Re-running skips prompts that are already in the output file.

Each prompt gets its own seed (--seed + line index in the prompt file), so a
response does not depend on which prompts were generated before it.
"""
import argparse
import importlib.metadata
import json
import time
from pathlib import Path

import mlx.core as mx
from huggingface_hub import snapshot_download
from mlx_lm import load, stream_generate
from mlx_lm.sample_utils import make_sampler

# Sampling settings are each developer's recommendation for chat use:
# Llama 3.1 from its generation_config.json, Qwen3 from the model card's
# non-thinking-mode advice. top_k 0 means no top-k filtering.
GENERATORS = {
    "llama-3.1-8b-instruct": {
        "repo": "mlx-community/Meta-Llama-3.1-8B-Instruct-bf16",
        "temp": 0.6, "top_p": 0.9, "top_k": 0,
    },
    "qwen3-8b": {
        "repo": "mlx-community/Qwen3-8B-bf16",
        "temp": 0.7, "top_p": 0.8, "top_k": 20,
    },
}
FALLBACK_SAMPLING = {"temp": 0.7, "top_p": 0.9, "top_k": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--generator", required=True, help=f"one of {sorted(GENERATORS)}, or any label with --model-repo")
    parser.add_argument("--model-repo", help="override the Hugging Face repo (for testing)")
    parser.add_argument("--prompts", type=Path, default=Path("data/processed/fava_prompts.jsonl"))
    parser.add_argument("--out", type=Path)
    parser.add_argument("--limit", type=int, help="only the first N prompts")
    # High enough that responses end on their own; FAVA's originals are not truncated.
    parser.add_argument("--max-tokens", type=int, default=2048)
    parser.add_argument("--temp", type=float, help="default: the generator's recommended value")
    parser.add_argument("--top-p", type=float, help="default: the generator's recommended value")
    parser.add_argument("--top-k", type=int, help="default: the generator's recommended value")
    # Off by default: prompts go in verbatim so responses are comparable to FAVA's originals.
    parser.add_argument("--suffix", default="", help="optional text appended to every prompt")
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()

    preset = GENERATORS.get(args.generator, FALLBACK_SAMPLING)
    repo = args.model_repo or preset["repo"]
    sampling = {
        key: preset[key] if getattr(args, key) is None else getattr(args, key)
        for key in ("temp", "top_p", "top_k")
    }
    out_path = args.out or Path("results/responses") / f"{args.generator}.jsonl"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    prompts = [json.loads(line) for line in args.prompts.open(encoding="utf-8")]
    todo = list(enumerate(prompts))[: args.limit]
    done = set()
    if out_path.exists():
        done = {json.loads(line)["prompt_id"] for line in out_path.open(encoding="utf-8")}
    todo = [(index, prompt) for index, prompt in todo if prompt["prompt_id"] not in done]
    print(f"{args.generator}: {len(done)} done, {len(todo)} to generate -> {out_path}", flush=True)
    if not todo:
        return

    local_path = snapshot_download(repo)
    model, tokenizer = load(local_path)
    sampler = make_sampler(**sampling)
    settings = {
        **sampling,
        "max_tokens": args.max_tokens,
        "enable_thinking": False,
        "suffix": args.suffix,
    }
    versions = {name: importlib.metadata.version(name) for name in ("mlx", "mlx-lm")}

    start = time.time()
    with out_path.open("a", encoding="utf-8") as handle:
        for count, (index, prompt) in enumerate(todo, 1):
            user_message = prompt["prompt"].strip()
            if args.suffix:
                user_message += f"\n\n{args.suffix}"
            # enable_thinking only affects Qwen3; other templates ignore it.
            prompt_text = tokenizer.apply_chat_template(
                [{"role": "user", "content": user_message}],
                add_generation_prompt=True,
                tokenize=False,
                enable_thinking=False,
            )
            token_ids = tokenizer.encode(prompt_text, add_special_tokens=False)

            seed = args.seed + index
            mx.random.seed(seed)
            pieces, last = [], None
            for last in stream_generate(model, tokenizer, token_ids, max_tokens=args.max_tokens, sampler=sampler):
                pieces.append(last.text)

            record = {
                "response_id": f"{args.generator}-{prompt['prompt_id']}",
                "generator": args.generator,
                **prompt,
                "response": "".join(pieces).strip(),
                "finish_reason": last.finish_reason,  # "length" means cut off at max_tokens
                "prompt_tokens": last.prompt_tokens,
                "response_tokens": last.generation_tokens,
                "seed": seed,
                "settings": settings,
                "prompt_text": prompt_text,
                "model_repo": repo,
                "model_revision": Path(local_path).name,
                "versions": versions,
            }
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
            handle.flush()
            print(
                f"[{count}/{len(todo)}] {prompt['prompt_id']} {last.generation_tokens} tok "
                f"{last.generation_tps:.1f} tok/s {last.finish_reason} "
                f"mem {last.peak_memory:.1f} GB elapsed {time.time() - start:.0f}s",
                flush=True,
            )


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Verify claims with VeriScore's fine-tuned verifier (needs an NVIDIA GPU).

    python src/verify_veriscore.py --limit 20     # smoke test: the first 20 claims
    python src/verify_veriscore.py                # every claim that has saved search results

Reads the claims in results/claims/veriscore/new.jsonl and the search results
in results/evidence/serper.jsonl (written by src/retrieve.py), and writes
results/verdicts/veriscore/llama3-claim-verifier.jsonl, one line per claim.
Claims without saved search results are left out. A claim that is already in
the output file is skipped, so an interrupted run can simply be started again.

This is the external baseline of the self-verification experiment. It judges
the same claims with the same search results as our two verifiers do in
`src/verify.py --evidence`.

The script calls VeriScore's own ClaimVerifier.verifying_claim: the same
instruction, layout of the search results, generation call, and clean-up of
the output as `python -m veriscore.veriscore`, with ten search results per
claim, which is VeriScore's default. Two things differ from VeriScore's setup:

- The model is loaded with Transformers and PEFT instead of Unsloth, as in
  src/extract.py: the released 4-bit base model plus the adapter.
- Sampling is off. The base model's generation settings sample with
  temperature 0.6 and top-p 0.9, and VeriScore does not override them, so its
  labels can change from run to run. Here decoding is greedy.

`output` is the model's answer as VeriScore keeps it. `verdict` is
"supported" or "unsupported" when the answer is that word, ignoring case, `#`
signs, and a final period, and "other" for anything else.

Setup: the packages pinned in results/claims/veriscore/runtime-lock.txt, and a
clone of https://github.com/Yixiao-Song/VeriScore next to this repository
(VeriScore's prompt files are read from that folder). The models are read from
the local Hugging Face cache only, so download SYX/llama3_based_claim_verifier
and its base model unsloth/llama-3-8b-Instruct-bnb-4bit first, or pass
--model-dir.
"""
import argparse
import importlib.metadata
import json
import os
import re
import sys
import time
from pathlib import Path

VERIFIER = "SYX/llama3_based_claim_verifier"
SEARCH_RESULTS = 10  # VeriScore's default for --search_res_num
PROMPT_FILES = ("verification_alpaca_template.txt", "verification_instruction_binary_no_demo.txt")
SPECIAL_TOKEN = re.compile(r"<\|[^|>]*\|>")


def read_jsonl(path):
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def installed_versions():
    versions = {}
    for name in ("veriscore", "torch", "transformers", "peft", "bitsandbytes"):
        try:
            versions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            versions[name] = None
    return versions


def cached_revision(repo):
    """Commit of the snapshot in the local Hugging Face cache, or None."""
    from huggingface_hub import snapshot_download
    try:
        return Path(snapshot_download(repo, local_files_only=True)).name
    except Exception:
        return None


def load(model_location):
    """VeriScore's ClaimVerifier around the adapter and its 4-bit base model, with greedy decoding.

    Call this from the VeriScore folder: the prompt files are opened relative to it.
    """
    import torch
    from peft import PeftConfig, PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from veriscore.claim_verifier import ClaimVerifier

    class Verifier(ClaimVerifier):
        def __init__(self):
            adapter = PeftConfig.from_pretrained(model_location, local_files_only=True)
            base = AutoModelForCausalLM.from_pretrained(
                adapter.base_model_name_or_path, device_map={"": 0},
                torch_dtype=torch.bfloat16, local_files_only=True, use_safetensors=True,
            )
            base.generation_config.do_sample = False
            base.generation_config.temperature = None
            base.generation_config.top_p = None
            self.model = PeftModel.from_pretrained(
                base, model_location, local_files_only=True, use_safetensors=True,
            ).eval()
            if self.model.generation_config.do_sample:
                sys.exit("sampling is still on after loading; the labels would not be reproducible")
            self.tokenizer = AutoTokenizer.from_pretrained(model_location, local_files_only=True)
            self.tokenizer.padding_side = "left"
            self.alpaca_prompt, self.instruction = (
                Path("prompt", name).read_text(encoding="utf-8") for name in PROMPT_FILES
            )
            self.base_model = adapter.base_model_name_or_path

    return Verifier()


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--claims", type=Path, default=Path("results/claims/veriscore/new.jsonl"))
    parser.add_argument("--evidence", type=Path, default=Path("results/evidence/serper.jsonl"))
    parser.add_argument("--out", type=Path, default=Path("results/verdicts/veriscore/llama3-claim-verifier.jsonl"))
    parser.add_argument("--limit", type=int, help="only the first N claims that have search results")
    parser.add_argument("--model", default=VERIFIER)
    parser.add_argument("--model-dir", type=Path, help="local snapshot of --model for offline loading")
    parser.add_argument("--veriscore-dir", type=Path, default=Path("../VeriScore"),
                        help="clone of the VeriScore repository; its prompt/ folder is used")
    args = parser.parse_args()

    evidence = {row["query"]: row["results"] for row in read_jsonl(args.evidence)}
    claims = [
        (record, index, claim)
        for record in read_jsonl(args.claims)
        for index, claim in enumerate(record["all_claims"])
    ]
    with_evidence = [item for item in claims if item[2].strip() in evidence]
    print(f"{len(claims) - len(with_evidence)} of {len(claims)} claims have no saved search results; left out", flush=True)

    out_path = args.out.resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out_path.exists():
        done = {(row["response_id"], row["claim_index"]) for row in read_jsonl(out_path)}
    todo = [item for item in with_evidence[: args.limit] if (item[0]["response_id"], item[1]) not in done]
    print(f"{len(done)} done, {len(todo)} to verify -> {out_path}", flush=True)
    if not todo:
        return

    veriscore_dir = args.veriscore_dir.resolve()
    missing = [name for name in PROMPT_FILES if not (veriscore_dir / "prompt" / name).exists()]
    if missing:
        sys.exit(f"{veriscore_dir}/prompt has no {', '.join(missing)}; "
                 "clone https://github.com/Yixiao-Song/VeriScore there or pass --veriscore-dir")
    model_location = args.model
    if args.model_dir is not None:
        if not args.model_dir.is_dir():
            parser.error(f"model directory does not exist: {args.model_dir}")
        model_location = str(args.model_dir.resolve())
    os.chdir(veriscore_dir)
    verifier = load(model_location)
    run = {
        "model": args.model,
        "model_revision": args.model_dir.resolve().name if args.model_dir else cached_revision(args.model),
        "base_model": verifier.base_model,
        "base_model_revision": cached_revision(verifier.base_model),
        "backend": "peft",
        "sampling": False,
        **installed_versions(),
    }

    start = time.time()
    with out_path.open("a", encoding="utf-8") as handle:
        for count, (record, index, claim) in enumerate(todo, 1):
            results = evidence[claim.strip()]
            (judged,), _, _ = verifier.verifying_claim({claim: results}, search_res_num=SEARCH_RESULTS)
            output = judged["verification_result"]
            word = SPECIAL_TOKEN.sub("", output).replace("#", "").strip().rstrip(".").strip().lower()
            handle.write(json.dumps({
                "response_id": record["response_id"],
                "generator": record["generator"],
                "claim_index": index,
                "claim": claim,
                "verdict": word if word in ("supported", "unsupported") else "other",
                "output": output,
                "search_results": min(len(results), SEARCH_RESULTS),
                "verifier": run,
            }, ensure_ascii=False) + "\n")
            handle.flush()
            if count % 50 == 0 or count == len(todo):
                elapsed = time.time() - start
                print(f"[{count}/{len(todo)}] {elapsed:.0f}s, {elapsed / count:.1f} s per claim", flush=True)


if __name__ == "__main__":
    main()

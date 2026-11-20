#!/usr/bin/env python3
"""Extract claims with VeriScore's fine-tuned extractor (needs an NVIDIA GPU).

    python src/extract.py --backend peft --source fava --limit 20     # smoke test
    python src/extract.py --backend peft --source fava                # the 285 unique FAVA responses
    python src/extract.py --backend peft --source new --ranks 1-35    # both models' responses to the sampled prompts

Writes results/claims/veriscore/<source>.jsonl, one line per response. A
response that is already in the output file is skipped, so an interrupted run
can simply be started again.

This uses VeriScore's own ClaimExtractor class: the same model, prompt
template, spaCy sentence splitting, generation call, and output parsing as
`python -m veriscore.extract_claims`. We run our own loop instead of that
command because the command drops our response ids, does not save the
sentences the claims came from, and starts from scratch after a crash.

--backend chooses how the model is loaded. `unsloth` is VeriScore's own
loader. `peft` loads the same released 4-bit base model and adapter with
Transformers and PEFT. The files in results/claims/veriscore/ were produced
with `peft`, because Unsloth crashed on our machine while loading the model.

Setup: the packages pinned in results/claims/veriscore/runtime-lock.txt, and a
clone of https://github.com/Yixiao-Song/VeriScore next to this repository
(VeriScore reads its prompt template from that folder). `peft` reads the
models from the local Hugging Face cache only, so download
SYX/mistral_based_claim_extractor and its base model first, or pass
--model-dir. How our run went is recorded in results/claims/veriscore/README.md.
"""
import argparse
import importlib.metadata
import json
import os
import sys
import time
from pathlib import Path

EXTRACTOR = "SYX/mistral_based_claim_extractor"


def parse_ranks(spec):
    ranks = []
    for part in spec.split(","):
        first, _, last = part.partition("-")
        ranks += range(int(first), int(last or first) + 1)
    return ranks


def read_jsonl(path):
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def load_fava():
    """One item per unique FAVA response (the file has one line per annotation)."""
    items = {}
    for row in read_jsonl("data/processed/fava_annotations.jsonl"):
        items.setdefault(row["response_id"], {
            "response_id": row["response_id"],
            "source": "fava",
            "generator": row["model"],
            "prompt": row["prompt"],
            "response": row["response"],
        })
    return list(items.values())


def load_new(ranks):
    """Both models' raw responses to the prompts at the given ranks of the annotation sample."""
    responses = {
        row["response_id"]: row
        for path in sorted(Path("results/responses").glob("*.jsonl"))
        for row in read_jsonl(path)
    }
    sample = {row["rank"]: row for row in read_jsonl("annotation/sample.jsonl")}
    items = []
    for rank in ranks:
        for response_id in sorted((sample[rank]["a"], sample[rank]["b"])):
            row = responses[response_id]
            items.append({
                "response_id": response_id,
                "source": "new",
                "generator": row["generator"],
                "prompt": row["prompt"],
                "response": row["response"],
            })
    return items


def installed_versions():
    versions = {}
    for name in ("veriscore", "unsloth", "torch", "transformers", "peft", "bitsandbytes", "spacy", "en_core_web_sm"):
        try:
            versions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            versions[name] = None
    return versions


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--source", required=True, choices=["fava", "new"])
    parser.add_argument("--ranks", default="1-35", help="for --source new: ranks in annotation/sample.jsonl")
    parser.add_argument("--limit", type=int, help="only the first N responses")
    parser.add_argument("--model", default=EXTRACTOR)
    parser.add_argument("--model-dir", type=Path,
                        help="local snapshot of --model for offline loading")
    parser.add_argument("--backend", choices=["unsloth", "peft"], default="unsloth",
                        help="model loader; peft uses the released 4-bit base and adapter")
    parser.add_argument("--veriscore-dir", type=Path, default=Path("../VeriScore"),
                        help="clone of the VeriScore repository; its prompt/ folder is used")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()

    items = load_fava() if args.source == "fava" else load_new(parse_ranks(args.ranks))
    items = items[: args.limit]
    out_path = (args.out or Path("results/claims/veriscore") / f"{args.source}.jsonl").resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    done = {row["response_id"] for row in read_jsonl(out_path)} if out_path.exists() else set()
    todo = [item for item in items if item["response_id"] not in done]
    print(f"{args.source}: {len(items) - len(todo)} done, {len(todo)} to extract -> {out_path}", flush=True)
    if not todo:
        return

    veriscore_dir = args.veriscore_dir.resolve()
    if not (veriscore_dir / "prompt" / "extraction_alpaca_template.txt").exists():
        sys.exit(f"{veriscore_dir} has no prompt/extraction_alpaca_template.txt; "
                 "clone https://github.com/Yixiao-Song/VeriScore there or pass --veriscore-dir")
    model_location = args.model
    if args.model_dir is not None:
        if not args.model_dir.is_dir():
            parser.error(f"model directory does not exist: {args.model_dir}")
        model_location = str(args.model_dir.resolve())
    # VeriScore opens ./prompt/... relative to the working directory.
    os.chdir(veriscore_dir)
    from veriscore.claim_extractor import ClaimExtractor

    class Extractor(ClaimExtractor):
        def __init__(self, model_location, backend):
            if backend == "unsloth":
                super().__init__(model_location, use_external_model=True)
                return

            import spacy
            import torch
            from peft import PeftConfig, PeftModel
            from transformers import AutoModelForCausalLM, AutoTokenizer

            adapter = PeftConfig.from_pretrained(model_location, local_files_only=True)
            base = AutoModelForCausalLM.from_pretrained(
                adapter.base_model_name_or_path, device_map={"": 0},
                torch_dtype=torch.bfloat16, local_files_only=True, use_safetensors=True,
            )
            self.model = PeftModel.from_pretrained(
                base, model_location, local_files_only=True, use_safetensors=True,
            ).eval()
            self.tokenizer = AutoTokenizer.from_pretrained(model_location, local_files_only=True)
            self.alpaca_prompt = Path("prompt/extraction_alpaca_template.txt").read_text(encoding="utf-8")
            self.spacy_nlp = spacy.load("en_core_web_sm")

        def get_sentence(self, text):
            # VeriScore marks the current sentence with str.replace(sentence, ...).
            # An empty sentence would put a marker between every character.
            return [sentence for sentence in super().get_sentence(text) if sentence]

    extractor = Extractor(model_location, args.backend)
    versions = installed_versions()

    start = time.time()
    with out_path.open("a", encoding="utf-8") as handle:
        for count, item in enumerate(todo, 1):
            began = time.time()
            response = item["response"].strip()
            sentences = extractor.get_sentence(response)
            _, per_sentence, all_claims, _, _ = extractor.qa_scanner_extractor(item["prompt"], response)
            if len(per_sentence) != len(sentences):
                sys.exit(f"{item['response_id']}: {len(sentences)} sentences but {len(per_sentence)} claim lists")
            claims = [[claim for claim in found if claim] for found in per_sentence]  # [None] means no claim
            handle.write(json.dumps({
                **item,
                "sentences": sentences,
                "claims": claims,
                "all_claims": all_claims,
                "seconds": round(time.time() - began, 1),
                "extractor": {"model": args.model, "backend": args.backend, **versions},
            }, ensure_ascii=False) + "\n")
            handle.flush()
            print(f"[{count}/{len(todo)}] {item['response_id']} {len(sentences)} sentences "
                  f"{len(all_claims)} claims {time.time() - began:.0f}s elapsed {time.time() - start:.0f}s", flush=True)


if __name__ == "__main__":
    main()

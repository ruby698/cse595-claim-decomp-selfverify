#!/usr/bin/env python3
"""How extraction and verification act together on our responses, as Markdown tables.

    python src/pipeline_table.py

E1 looks at the extractor and E2 at the verifiers. This script follows each
marked error through both stages of the pipeline, on the 70 annotated
responses, and shows what the two stages together do to the factuality score.

1. What becomes of a marked error. An error span is
   - lost in extraction if no claim states it (results/alignment/new_spans.jsonl),
   - missed in verification if claims state it and the verifier calls all of them true,
   - caught if the verifier calls at least one of them false.
2. Which stage loses more: of the errors that are not caught, the share lost
   in extraction.
3. The factuality score that the pipeline would report, the share of a
   generator's claims that the verifier calls true, next to the share that the
   annotation calls true. The score cannot see an error that was lost in
   extraction, so the reference is itself too high; table 1 has those errors.
4. The gap between the two generators' scores, annotated and reported: does
   the pipeline still tell the more factual generator from the less factual one?

A verifier is one of the two generators, without or with search results
(src/verify.py), or VeriScore's fine-tuned verifier with search results
(src/verify_veriscore.py). A row uses the responses that have that verifier's
verdicts. Every interval is a 95% percentile bootstrap interval over prompts.

Standard library only.
"""
import argparse
import collections
import json
import random
from pathlib import Path

MODELS = ("llama-3.1-8b-instruct", "qwen3-8b")
SHORT = {"llama-3.1-8b-instruct": "Llama", "qwen3-8b": "Qwen"}
SPANS = Path("results/alignment/new_spans.jsonl")
LABELS = Path("results/alignment/new_claims.jsonl")
VERDICTS = Path("results/verdicts")
SEED = 595
# name, file, the verdict that means "true", and the model if it is one of the generators
VERIFIERS = (
    ("Llama, no evidence", "noevidence/llama-3.1-8b-instruct.jsonl", "true", MODELS[0]),
    ("Qwen, no evidence", "noevidence/qwen3-8b.jsonl", "true", MODELS[1]),
    ("Llama, evidence", "evidence/llama-3.1-8b-instruct.jsonl", "true", MODELS[0]),
    ("Qwen, evidence", "evidence/qwen3-8b.jsonl", "true", MODELS[1]),
    ("VeriScore verifier, evidence", "veriscore/llama3-claim-verifier.jsonl", "supported", None),
)


def read_jsonl(path):
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def prompt_of(response_id):
    return response_id.rsplit("-", 1)[1]


def percent(value):
    return "n/a" if value is None else f"{100 * value:.1f}"


def share(count, total):
    return count / total if total else None


def interval(values, signed=False):
    values = sorted(value for value in values if value is not None)
    if not values:
        return "n/a"
    sign = "+" if signed else ""
    low, high = values[int(0.025 * len(values))], values[int(0.975 * len(values)) - 1]
    return f"[{100 * low:{sign}.1f}, {100 * high:{sign}.1f}]"


def row(*cells):
    print("| " + " | ".join(str(cell) for cell in cells) + " |")


def fates(spans, called_true):
    """Counts of lost, missed, and caught among the spans whose claims all have a verdict."""
    counts = collections.Counter()
    for span in spans:
        keys = [(span["response_id"], index) for index in span["claims"]]
        if any(key not in called_true for key in keys):
            continue
        if not keys:
            counts["lost"] += 1
        elif all(called_true[key] for key in keys):
            counts["missed"] += 1
        else:
            counts["caught"] += 1
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--resamples", type=int, default=10000)
    args = parser.parse_args()
    rng = random.Random(SEED)

    spans = read_jsonl(SPANS)
    labels = read_jsonl(LABELS)
    spans_by_prompt, labels_by_prompt = collections.defaultdict(list), collections.defaultdict(list)
    for span in spans:
        spans_by_prompt[prompt_of(span["response_id"])].append(span)
    for label in labels:
        labels_by_prompt[prompt_of(label["response_id"])].append(label)

    verifiers = []
    for name, file, true_word, model in VERIFIERS:
        path = VERDICTS / file
        if path.exists():
            called_true = {(r["response_id"], r["claim_index"]): r["verdict"] == true_word for r in read_jsonl(path)}
            covered = {response_id for response_id, _ in called_true}
            prompts = sorted({prompt_of(response_id) for response_id in covered})
            verifiers.append((name, model, called_true, covered, prompts))

    print("# Extraction and verification together")
    print(f"\n{len(spans)} marked error spans and {len(labels)} claims in "
          f"{len({label['response_id'] for label in labels})} responses to {len(labels_by_prompt)} prompts. "
          f"Shares are in percent. {args.resamples} bootstrap resamples of the prompts, seed {SEED}.")

    print("\n## 1. What becomes of a marked error\n")
    row("Verifier", "Responses of", "", "Error spans", "Lost in extraction", "Missed in verification", "Caught", "95% interval of caught")
    row("---", "---", "---", *["---:"] * 5)
    stage = []
    for name, model, called_true, covered, prompts in verifiers:
        for generator in MODELS:
            def counts(names):
                return fates([span for prompt in names for span in spans_by_prompt[prompt]
                              if span["generator"] == generator and span["response_id"] in covered], called_true)
            observed = counts(prompts)
            total = sum(observed.values())
            resampled = []
            for _ in range(args.resamples):
                sample = counts(rng.choices(prompts, k=len(prompts)))
                resampled.append(share(sample["caught"], sum(sample.values())))
            kind = "" if model is None else "self" if model == generator else "cross"
            row(name, SHORT[generator], kind, total, percent(share(observed["lost"], total)),
                percent(share(observed["missed"], total)), percent(share(observed["caught"], total)), interval(resampled))
            stage.append((name, SHORT[generator], observed))

    print("\n## 2. Which stage loses more\n")
    print("Of the error spans that are not caught, the share that was already lost in extraction.\n")
    row("Verifier", "Responses of", "Not caught", "Of these, lost in extraction")
    row("---", "---", "---:", "---:")
    for name, generator, observed in stage:
        not_caught = observed["lost"] + observed["missed"]
        row(name, generator, not_caught, percent(share(observed["lost"], not_caught)))

    print("\n## 3. The factuality score\n")
    print("The share of a generator's claims that the annotation calls true, and that each verifier calls true. "
          "\"Reported minus annotated\" is how far the pipeline's score is from the annotated one, in points.\n")
    row("Verifier", "Claims of", "Claims", "Annotated true", "Called true", "Reported minus annotated", "95% interval")
    row("---", "---", *["---:"] * 5)
    def scores(names, generator, called_true):
        rows = [label for prompt in names for label in labels_by_prompt[prompt]
                if label["generator"] == generator and (label["response_id"], label["claim_index"]) in called_true]
        annotated = share(sum(label["label"] == "true" for label in rows), len(rows))
        reported = share(sum(called_true[label["response_id"], label["claim_index"]] for label in rows), len(rows))
        return len(rows), annotated, reported

    for name, model, called_true, covered, prompts in verifiers:
        for generator in MODELS:
            total, annotated, reported = scores(prompts, generator, called_true)
            resampled = []
            for _ in range(args.resamples):
                _, a, r = scores(rng.choices(prompts, k=len(prompts)), generator, called_true)
                resampled.append(None if a is None else r - a)
            row(name, SHORT[generator], total, percent(annotated), percent(reported),
                f"{100 * (reported - annotated):+.1f}", interval(resampled, signed=True))

    first, second = MODELS
    print("\n## 4. The gap between the generators\n")
    print(f"The score of {SHORT[first]}'s claims minus the score of {SHORT[second]}'s, in points: "
          "by the annotation, and as each verifier reports it.\n")
    row("Verifier", "Annotated gap", "Reported gap", "Reported minus annotated", "95% interval")
    row("---", *["---:"] * 4)

    def gaps(names, called_true):
        (_, a1, r1), (_, a2, r2) = (scores(names, generator, called_true) for generator in MODELS)
        if None in (a1, a2):
            return None, None
        return a1 - a2, r1 - r2

    for name, model, called_true, covered, prompts in verifiers:
        annotated, reported = gaps(prompts, called_true)
        resampled = []
        for _ in range(args.resamples):
            a, r = gaps(rng.choices(prompts, k=len(prompts)), called_true)
            resampled.append(None if a is None else r - a)
        row(name, f"{100 * annotated:+.1f}", f"{100 * reported:+.1f}", f"{100 * (reported - annotated):+.1f}",
            interval(resampled, signed=True))


if __name__ == "__main__":
    main()

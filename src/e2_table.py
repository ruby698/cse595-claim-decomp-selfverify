#!/usr/bin/env python3
"""Print the self vs. cross verification table for the labelled claims.

    python src/e2_table.py            # every marked error makes a claim false
    python src/e2_table.py --strict   # leave out claims whose only errors are subjective or unverifiable

Joins results/alignment/new_claims.jsonl (labels) with
results/verdicts/noevidence/<verifier>.jsonl (verdicts). For each verifier and
generator it reports

    miss         share of false claims that the verifier called true
    false alarm  share of true claims that the verifier called false
    AUROC        how well logprob_true - logprob_false ranks true above false

"Self minus cross" is the mean of the two self cells minus the mean of the two
cross cells. It removes "this generator makes harder errors" and "this verifier
is lenient overall". Its interval comes from resampling prompts, because the
claims of one prompt are not independent.

This is a first look. The tests for the report belong in src/stats.py.

Standard library only.
"""
import argparse
import collections
import json
import math
import random
from pathlib import Path

MODELS = ("llama-3.1-8b-instruct", "qwen3-8b")
LABELS = Path("results/alignment/new_claims.jsonl")
VERDICTS = Path("results/verdicts/noevidence")
CLEAR_ERRORS = {"entity", "relation", "contradictory", "invented"}
MEASURES = (("miss", "miss rate"), ("false_alarm", "false-alarm rate"), ("auroc", "AUROC"))
SEED = 595


def auroc(true_scores, false_scores):
    """Probability that a true claim scores above a false one; ties count half."""
    if not true_scores or not false_scores:
        return math.nan
    ranked = sorted([(score, 1) for score in true_scores] + [(score, 0) for score in false_scores])
    rank_sum, start = 0.0, 0
    while start < len(ranked):
        end = start
        while end < len(ranked) and ranked[end][0] == ranked[start][0]:
            end += 1
        rank_sum += (start + end + 1) / 2 * sum(is_true for _, is_true in ranked[start:end])
        start = end
    return (rank_sum - len(true_scores) * (len(true_scores) + 1) / 2) / (len(true_scores) * len(false_scores))


def cells(claims):
    table = {}
    for verifier in MODELS:
        for generator in MODELS:
            own = [claim for claim in claims if claim["generator"] == generator]
            false = [claim for claim in own if claim["false"]]
            true = [claim for claim in own if not claim["false"]]
            table[verifier, generator] = {
                "false": len(false),
                "true": len(true),
                "miss": sum(claim["verdict"][verifier] for claim in false) / len(false) if false else math.nan,
                "false_alarm": sum(not claim["verdict"][verifier] for claim in true) / len(true) if true else math.nan,
                "auroc": auroc([claim["score"][verifier] for claim in true], [claim["score"][verifier] for claim in false]),
            }
    return table


def self_minus_cross(table, measure):
    first, second = MODELS
    return (table[first, first][measure] + table[second, second][measure]) / 2 \
        - (table[first, second][measure] + table[second, first][measure]) / 2


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--strict", action="store_true",
                        help="leave out claims whose only errors are subjective or unverifiable")
    parser.add_argument("--resamples", type=int, default=2000)
    args = parser.parse_args()

    verdicts = {
        verifier: {
            (row["response_id"], row["claim_index"]): row
            for row in map(json.loads, (VERDICTS / f"{verifier}.jsonl").open(encoding="utf-8"))
        }
        for verifier in MODELS
    }
    claims = []
    for label in map(json.loads, LABELS.open(encoding="utf-8")):
        false = label["label"] == "false"
        if args.strict and false and not CLEAR_ERRORS & set(label["error_types"]):
            continue
        key = (label["response_id"], label["claim_index"])
        rows = {verifier: verdicts[verifier][key] for verifier in MODELS}
        claims.append({
            "generator": label["generator"],
            "prompt": label["response_id"].rsplit("-", 1)[1],
            "false": false,
            "verdict": {verifier: row["verdict"] == "true" for verifier, row in rows.items()},
            "score": {verifier: row["logprob_true"] - row["logprob_false"] for verifier, row in rows.items()},
        })

    by_prompt = collections.defaultdict(list)
    for claim in claims:
        by_prompt[claim["prompt"]].append(claim)
    prompts = sorted(by_prompt)
    print(f"{len(claims)} claims from {len(prompts)} prompts" + (", strict labels" if args.strict else ""))

    table = cells(claims)
    print(f"\n{'verifier':<23}{'generator':<23}{'':<6}{'false':>6}{'true':>6}{'miss':>7}{'f.alarm':>9}{'AUROC':>7}")
    for (verifier, generator), cell in table.items():
        kind = "self" if verifier == generator else "cross"
        print(f"{verifier:<23}{generator:<23}{kind:<6}{cell['false']:>6}{cell['true']:>6}"
              f"{cell['miss']:>7.3f}{cell['false_alarm']:>9.3f}{cell['auroc']:>7.3f}")

    rng = random.Random(SEED)
    resampled = collections.defaultdict(list)
    for _ in range(args.resamples):
        sample = [claim for prompt in rng.choices(prompts, k=len(prompts)) for claim in by_prompt[prompt]]
        sample_table = cells(sample)
        for measure, _ in MEASURES:
            value = self_minus_cross(sample_table, measure)
            if not math.isnan(value):
                resampled[measure].append(value)
    print(f"\nself minus cross, with a 95% interval from {args.resamples} resamples of the prompts")
    for measure, name in MEASURES:
        values = sorted(resampled[measure])
        low, high = values[int(0.025 * len(values))], values[int(0.975 * len(values)) - 1]
        print(f"  {name:<17}{self_minus_cross(table, measure):+.3f}  [{low:+.3f}, {high:+.3f}]")


if __name__ == "__main__":
    main()

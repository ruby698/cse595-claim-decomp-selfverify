#!/usr/bin/env python3
"""Print the self vs. cross verification tables for the labelled claims.

    python src/e2_table.py            # every marked error makes a claim false
    python src/e2_table.py --strict   # leave out claims whose only errors are subjective or unverifiable
    python src/e2_table.py --without gemini   # ignore the errors marked in annotation/labels/gemini.jsonl

Joins results/alignment/new_claims.jsonl (labels) with
results/verdicts/<condition>/<verifier>.jsonl (verdicts), for the conditions
"noevidence" and "evidence". For each condition, verifier, and generator it
reports

    miss         share of false claims that the verifier called true
    false alarm  share of true claims that the verifier called false
    AUROC        how well logprob_true - logprob_false ranks true above false

"Self minus cross" is the mean of the two self cells minus the mean of the two
cross cells. It removes "this generator makes harder errors" and "this verifier
is lenient overall". "Evidence minus no evidence" is how much a number changes
when the verifiers read search results, on the claims judged under both
conditions; "all cells" is the mean of the four cells. The intervals come from
resampling prompts, because the claims of one prompt are not independent.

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
CONDITIONS = ("noevidence", "evidence")
LABELS = Path("results/alignment/new_claims.jsonl")
VERDICTS = Path("results/verdicts")
BASELINE = VERDICTS / "veriscore" / "llama3-claim-verifier.jsonl"  # written by src/verify_veriscore.py
CLEAR_ERRORS = {"entity", "relation", "contradictory", "invented"}
MEASURES = (("miss", "miss rate"), ("false_alarm", "false-alarm rate"), ("auroc", "AUROC"))
SEED = 595


def load(strict, without=()):
    """Return the labelled claims with their verdicts, and the conditions that have verdict files.

    The errors marked by the annotators named in `without` are ignored, and a
    response that only they annotated is left out.

    `baseline` is the verdict of VeriScore's verifier: True for "supported", False for
    "unsupported", None if the claim has no such verdict.
    """
    baseline = {}
    if BASELINE.exists():
        baseline = {(row["response_id"], row["claim_index"]): row["verdict"]
                    for row in map(json.loads, BASELINE.open(encoding="utf-8"))}
    verdicts = {}
    for condition in CONDITIONS:
        paths = [VERDICTS / condition / f"{verifier}.jsonl" for verifier in MODELS]
        if all(path.exists() for path in paths):
            verdicts[condition] = [
                {(row["response_id"], row["claim_index"]): row for row in map(json.loads, path.open(encoding="utf-8"))}
                for path in paths
            ]
    claims = []
    for label in map(json.loads, LABELS.open(encoding="utf-8")):
        if not set(label["annotators"]) - set(without):
            continue
        error_types = sorted({error["type"] for error in label["errors"] if error["annotator"] not in without})
        false = bool(error_types)
        if strict and false and not CLEAR_ERRORS & set(error_types):
            continue
        key = (label["response_id"], label["claim_index"])
        claim = {
            "generator": label["generator"],
            "prompt": label["response_id"].rsplit("-", 1)[1],
            "false": false,
            "error_types": error_types,
            "baseline": {"supported": True, "unsupported": False}.get(baseline.get(key)),
            "verdict": {},
            "score": {},
        }
        for condition, by_verifier in verdicts.items():
            if all(key in rows for rows in by_verifier):
                for verifier, rows in zip(MODELS, by_verifier):
                    claim["verdict"][condition, verifier] = rows[key]["verdict"] == "true"
                    claim["score"][condition, verifier] = rows[key]["logprob_true"] - rows[key]["logprob_false"]
        claims.append(claim)
    return claims, list(verdicts)


def judged(claims, condition):
    return [claim for claim in claims if (condition, MODELS[0]) in claim["verdict"]]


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


def cells(claims, condition):
    table = {}
    for verifier in MODELS:
        for generator in MODELS:
            own = [claim for claim in claims if claim["generator"] == generator]
            false = [claim for claim in own if claim["false"]]
            true = [claim for claim in own if not claim["false"]]
            called_true = [claim["verdict"][condition, verifier] for claim in false]
            called_false = [not claim["verdict"][condition, verifier] for claim in true]
            table[verifier, generator] = {
                "false": len(false),
                "true": len(true),
                "miss": sum(called_true) / len(false) if false else math.nan,
                "false_alarm": sum(called_false) / len(true) if true else math.nan,
                "auroc": auroc([claim["score"][condition, verifier] for claim in true],
                               [claim["score"][condition, verifier] for claim in false]),
            }
    return table


def self_minus_cross(table, measure):
    first, second = MODELS
    return (table[first, first][measure] + table[second, second][measure]) / 2 \
        - (table[first, second][measure] + table[second, first][measure]) / 2


def contrasts(claims, conditions):
    """Self minus cross under each condition, and the change from no evidence to evidence."""
    values = {}
    for condition in conditions:
        table = cells(judged(claims, condition), condition)
        for measure, _ in MEASURES:
            values[condition, "self minus cross", measure] = self_minus_cross(table, measure)
    if len(conditions) == len(CONDITIONS):
        both = [claim for claim in claims if len(claim["verdict"]) == len(CONDITIONS) * len(MODELS)]
        before, after = (cells(both, condition) for condition in CONDITIONS)
        for measure, _ in MEASURES:
            values["change", "all cells", measure] = \
                sum(after[cell][measure] - before[cell][measure] for cell in after) / len(after)
            values["change", "self minus cross", measure] = \
                self_minus_cross(after, measure) - self_minus_cross(before, measure)
    return values


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--strict", action="store_true",
                        help="leave out claims whose only errors are subjective or unverifiable")
    parser.add_argument("--without", nargs="+", default=[], metavar="NAME", help="ignore these annotators' errors")
    parser.add_argument("--resamples", type=int, default=2000)
    args = parser.parse_args()

    claims, conditions = load(args.strict, args.without)
    by_prompt = collections.defaultdict(list)
    for claim in claims:
        by_prompt[claim["prompt"]].append(claim)
    prompts = sorted(by_prompt)
    print(f"{len(claims)} labelled claims from {len(prompts)} prompts" + (", strict labels" if args.strict else ""))

    for condition in conditions:
        rows = judged(claims, condition)
        print(f"\n{condition}: {len(rows)} claims")
        print(f"{'verifier':<23}{'generator':<23}{'':<6}{'false':>6}{'true':>6}{'miss':>7}{'f.alarm':>9}{'AUROC':>7}")
        for (verifier, generator), cell in cells(rows, condition).items():
            kind = "self" if verifier == generator else "cross"
            print(f"{verifier:<23}{generator:<23}{kind:<6}{cell['false']:>6}{cell['true']:>6}"
                  f"{cell['miss']:>7.3f}{cell['false_alarm']:>9.3f}{cell['auroc']:>7.3f}")

    rng = random.Random(SEED)
    resampled = collections.defaultdict(list)
    for _ in range(args.resamples):
        sample = [claim for prompt in rng.choices(prompts, k=len(prompts)) for claim in by_prompt[prompt]]
        for key, value in contrasts(sample, conditions).items():
            if not math.isnan(value):
                resampled[key].append(value)

    print(f"\n95% intervals from {args.resamples} resamples of the prompts")
    headings = {condition: f"{condition}, self minus cross" for condition in conditions}
    headings["change"] = "evidence minus no evidence"
    last = None
    for (group, contrast, measure), value in contrasts(claims, conditions).items():
        if group != last:
            print(headings[group])
            last = group
        values = sorted(resampled[group, contrast, measure])
        low, high = values[int(0.025 * len(values))], values[int(0.975 * len(values)) - 1]
        name = dict(MEASURES)[measure]
        label = f"{contrast}, {name}" if group == "change" else name
        print(f"  {label:<35}{value:+.3f}  [{low:+.3f}, {high:+.3f}]")


if __name__ == "__main__":
    main()

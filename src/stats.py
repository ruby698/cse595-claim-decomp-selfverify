#!/usr/bin/env python3
"""Tests for the self-verification experiment (E2), as Markdown tables.

    python src/stats.py            # every marked error makes a claim false
    python src/stats.py --strict   # leave out claims whose only errors are subjective or unverifiable
    python src/stats.py --without gemini   # ignore the errors marked in annotation/labels/gemini.jsonl

Uses the labelled claims and verdicts that src/e2_table.py reads; that file
defines the measures and "self minus cross". The tables are

1. the four cells, without and with evidence,
2. self minus cross under each condition,
3. evidence minus no evidence,
4. the miss rate by error type,
5. VeriScore's fine-tuned verifier on the same claims and search results, if
   results/verdicts/veriscore/ has its verdicts (src/verify_veriscore.py).

Every interval is a 95% percentile bootstrap interval over prompts: over the
prompts that have the verdicts a quantity needs, so a condition that covers
fewer prompts is resampled from those. Every p-value is two-sided and comes
from a permutation test over prompts:

- Self minus cross: each prompt, with probability one half, has the generator
  labels of its two responses swapped. If a verifier treats its own claims
  like the other model's, the swap does not change the distribution of the
  contrast.
- Evidence minus no evidence: each prompt, with probability one half, has its
  verdicts with and without evidence swapped.

The prompt is the unit in both, because the claims of one prompt are not
independent and the two responses to a prompt share its topic.

In table 4 a claim counts under every error type it carries. A type gets an
interval only if each generator has at least MIN_CLAIMS false claims of it.

In table 5 "supported" counts as a verdict of true. The verifier is neither
generator, so its row for a generator shows how hard that generator's claims
are for an outside model; the p-value of the difference between the generators
comes from the same swap of generator labels.

Standard library only.
"""
import argparse
import collections
import math
import random

from e2_table import CONDITIONS, MEASURES, MODELS, SEED, cells, contrasts, judged, load, self_minus_cross

TYPES = ("entity", "relation", "contradictory", "invented", "subjective", "unverifiable")
SHORT = {"llama-3.1-8b-instruct": "Llama", "qwen3-8b": "Qwen"}
NAMES = {"noevidence": "No evidence", "evidence": "Evidence"}
MIN_CLAIMS = 10


def number(value, measure, signed=False):
    """Rates in percent or percentage points; AUROC as it is."""
    if math.isnan(value):
        return "n/a"
    sign = "+" if signed else ""
    return f"{value:{sign}.3f}" if measure == "auroc" else f"{100 * value:{sign}.1f}"


def interval(values, measure):
    values = sorted(values)
    low, high = values[int(0.025 * len(values))], values[int(0.975 * len(values)) - 1]
    return f"[{number(low, measure, True)}, {number(high, measure, True)}]"


def p_value(observed, null):
    extreme = sum(abs(value) >= abs(observed) - 1e-12 for value in null)
    return f"{(1 + extreme) / (1 + len(null)):.4f}"


def type_contrasts(claims, conditions):
    """Self minus cross of the miss rate, for the false claims of each error type."""
    values = {}
    for condition in conditions:
        false = [claim for claim in judged(claims, condition) if claim["false"]]
        for kind in TYPES:
            table = cells([claim for claim in false if kind in claim["error_types"]], condition)
            values[condition, kind] = (self_minus_cross(table, "miss"), table)
    return values


def baseline_rates(claims):
    """Miss and false-alarm rate of VeriScore's verifier on each generator's claims, and Qwen minus Llama."""
    rates = {}
    for generator in MODELS:
        own = [claim for claim in claims if claim["generator"] == generator and claim["baseline"] is not None]
        false = [claim for claim in own if claim["false"]]
        true = [claim for claim in own if not claim["false"]]
        rates[generator, "false"], rates[generator, "true"] = len(false), len(true)
        rates[generator, "miss"] = sum(claim["baseline"] for claim in false) / len(false) if false else math.nan
        rates[generator, "false_alarm"] = sum(not claim["baseline"] for claim in true) / len(true) if true else math.nan
    first, second = MODELS
    for measure in ("miss", "false_alarm"):
        rates["difference", measure] = rates[second, measure] - rates[first, measure]
    return rates


def with_generators_swapped(claims):
    first, second = MODELS
    other = {first: second, second: first}
    return [dict(claim, generator=other[claim["generator"]]) for claim in claims]


def with_conditions_swapped(claims):
    before, after = CONDITIONS
    other = {before: after, after: before}
    return [
        dict(claim, **{field: {(other[condition], verifier): value
                               for (condition, verifier), value in claim[field].items()}
                       for field in ("verdict", "score")})
        for claim in claims
    ]


def row(*cells_):
    print("| " + " | ".join(str(cell) for cell in cells_) + " |")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--strict", action="store_true",
                        help="leave out claims whose only errors are subjective or unverifiable")
    parser.add_argument("--without", nargs="+", default=[], metavar="NAME", help="ignore these annotators' errors")
    parser.add_argument("--resamples", type=int, default=10000)
    parser.add_argument("--permutations", type=int, default=10000)
    args = parser.parse_args()

    claims, conditions = load(args.strict, args.without)
    by_prompt = collections.defaultdict(list)
    for claim in claims:
        by_prompt[claim["prompt"]].append(claim)
    prompts = sorted(by_prompt)
    both = len(conditions) == len(CONDITIONS)
    rng = random.Random(SEED)

    observed = contrasts(claims, conditions)
    observed_types = type_contrasts(claims, conditions)
    observed_baseline = baseline_rates(claims)
    resampled, resampled_types = collections.defaultdict(list), collections.defaultdict(list)
    resampled_baseline, null_baseline = collections.defaultdict(list), collections.defaultdict(list)

    def resample(names):
        return [claim for prompt in rng.choices(names, k=len(names)) for claim in by_prompt[prompt]]

    # A quantity is resampled over the prompts that have the verdicts it needs, so that
    # prompts without search results do not thin out the samples of the evidence condition.
    having = {condition: sorted({claim["prompt"] for claim in judged(claims, condition)}) for condition in conditions}
    having_all = sorted(set.intersection(*(set(names) for names in having.values())))
    having_baseline = sorted({claim["prompt"] for claim in claims if claim["baseline"] is not None})
    for _ in range(args.resamples):
        for condition in conditions:
            sample = resample(having[condition])
            for key, value in contrasts(sample, [condition]).items():
                if not math.isnan(value):
                    resampled[key].append(value)
            for key, (value, _) in type_contrasts(sample, [condition]).items():
                if not math.isnan(value):
                    resampled_types[key].append(value)
        if both:
            for key, value in contrasts(resample(having_all), conditions).items():
                if key[0] == "change" and not math.isnan(value):
                    resampled[key].append(value)
        if having_baseline:
            for key, value in baseline_rates(resample(having_baseline)).items():
                if key[1] in ("miss", "false_alarm") and not math.isnan(value):
                    resampled_baseline[key].append(value)

    null = collections.defaultdict(list)
    swaps = [("self minus cross", {prompt: with_generators_swapped(rows) for prompt, rows in by_prompt.items()})]
    if both:
        swaps.append(("change", {prompt: with_conditions_swapped(rows) for prompt, rows in by_prompt.items()}))
    for tested, swapped in swaps:
        for _ in range(args.permutations):
            sample = [claim for prompt in prompts
                      for claim in (swapped if rng.random() < 0.5 else by_prompt)[prompt]]
            for key, value in contrasts(sample, conditions).items():
                if (key[0] == "change") == (tested == "change"):
                    null[key].append(value)
            if tested != "change":
                rates = baseline_rates(sample)
                for measure in ("miss", "false_alarm"):
                    null_baseline[measure].append(rates["difference", measure])

    print("# E2: self vs. cross verification" + (", strict labels" if args.strict else "")
          + (f", without {' and '.join(args.without)}" if args.without else ""))
    print(f"\n{len(claims)} labelled claims from {len(prompts)} prompts. Rates are in percent and their "
          f"differences in percentage points. {args.resamples} bootstrap resamples and "
          f"{args.permutations} permutations of the prompts, seed {SEED}.")
    for condition in conditions:
        rows = judged(claims, condition)
        print(f"\n- {NAMES[condition]}: {len(rows)} claims from {len({claim['prompt'] for claim in rows})} prompts.")

    print("\n## 1. The four cells\n")
    row("Condition", "Verifier", "Generator", "", "False claims", "True claims", "Miss rate", "False-alarm rate", "AUROC")
    row(*["---"] * 4, *["---:"] * 5)
    for condition in conditions:
        for (verifier, generator), cell in cells(judged(claims, condition), condition).items():
            row(NAMES[condition], SHORT[verifier], SHORT[generator], "self" if verifier == generator else "cross",
                cell["false"], cell["true"], number(cell["miss"], "miss"),
                number(cell["false_alarm"], "false_alarm"), number(cell["auroc"], "auroc"))

    print("\n## 2. Self minus cross\n")
    row("Condition", "Measure", "Self minus cross", "95% interval", "p")
    row("---", "---", "---:", "---:", "---:")
    for condition in conditions:
        for measure, name in MEASURES:
            key = (condition, "self minus cross", measure)
            row(NAMES[condition], name, number(observed[key], measure, True),
                interval(resampled[key], measure), p_value(observed[key], null[key]))

    if both:
        print("\n## 3. Evidence minus no evidence\n")
        row("Quantity", "Measure", "Change", "95% interval", "p")
        row("---", "---", "---:", "---:", "---:")
        for quantity, title in (("all cells", "Mean of the four cells"), ("self minus cross", "Self minus cross")):
            for measure, name in MEASURES:
                key = ("change", quantity, measure)
                row(title, name, number(observed[key], measure, True),
                    interval(resampled[key], measure), p_value(observed[key], null[key]))

    print("\n## 4. Miss rate by error type\n")
    first, second = MODELS
    order = ((first, first), (first, second), (second, first), (second, second))
    row("Condition", "Error type", f"False claims ({SHORT[first]} / {SHORT[second]})",
        *[f"{SHORT[verifier]} on {SHORT[generator]}" for verifier, generator in order],
        "Self minus cross", "95% interval")
    row("---", "---", *["---:"] * 7)
    for condition in conditions:
        for kind in TYPES:
            value, table = observed_types[condition, kind]
            counts = [table[model, model]["false"] for model in MODELS]
            enough = min(counts) >= MIN_CLAIMS
            row(NAMES[condition], kind, f"{counts[0]} / {counts[1]}",
                *[number(table[cell]["miss"], "miss") for cell in order],
                number(value, "miss", True),
                interval(resampled_types[condition, kind], "miss") if enough else "too few claims")

    with_baseline = [claim for claim in claims if claim["baseline"] is not None]
    if with_baseline:
        print("\n## 5. VeriScore's verifier with evidence\n")
        print(f"{len(with_baseline)} claims from {len({claim['prompt'] for claim in with_baseline})} prompts.\n")
        row("Claims of", "False claims", "True claims", "Miss rate", "95% interval", "False-alarm rate", "95% interval")
        row("---", *["---:"] * 6)
        for generator in MODELS:
            row(SHORT[generator], observed_baseline[generator, "false"], observed_baseline[generator, "true"],
                *[text for measure in ("miss", "false_alarm")
                  for text in (number(observed_baseline[generator, measure], measure),
                               interval(resampled_baseline[generator, measure], measure).replace("+", ""))])
        first, second = MODELS
        print()
        row(f"{SHORT[second]} minus {SHORT[first]}", "Difference", "95% interval", "p")
        row("---", "---:", "---:", "---:")
        for measure, name in MEASURES[:2]:
            row(name, number(observed_baseline["difference", measure], measure, True),
                interval(resampled_baseline["difference", measure], measure),
                p_value(observed_baseline["difference", measure], null_baseline[measure]))


if __name__ == "__main__":
    main()

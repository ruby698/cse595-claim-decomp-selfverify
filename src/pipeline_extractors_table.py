#!/usr/bin/env python3
"""E3 with three extractors: does a pipeline that keeps more errors as claims catch more of them?

    python src/pipeline_extractors_table.py > results/tables/e3_extractors.md

src/pipeline_table.py follows each marked error of our responses through
VeriScore's extractor and a verifier. This script does the same for the claims
that each generator wrote as the extractor (src/extract_mlx.py), verified by
the two generators (src/verify.py --extractor NAME), and sets the three
extractors side by side.

1. What becomes of a marked error, by extractor and verifier: lost in
   extraction if no claim states it, missed in verification if the verifier
   calls every claim that states it true, and caught otherwise.
2. The same shares with a generator as the extractor minus the shares with
   VeriScore's extractor, for the same verifier.
3. The verifiers on each extractor's claims: miss rate on false claims,
   false-alarm rate on true claims, and the self effect of E2 (the mean of the
   two cells in which a model verifies claims from its own responses minus the
   mean of the two other cells), with a permutation test.
4. One model in every role. Without evidence each response was split into
   claims by each generator and verified by each generator, which gives eight
   pipelines. The share of marked errors caught in each, and the difference it
   makes that the extractor, or the verifier, is the model that wrote the
   response.
5. The factuality score by extractor and verifier, against the annotation,
   and the gap between the two generators in each.

A verifier is listed for an extractor only if its verdicts cover every claim
of that extractor. Every interval is a 95% percentile bootstrap interval over
prompts; a prompt has one response of each generator. Every p-value is
two-sided and comes from the permutation test of src/stats.py: each prompt,
with probability one half, has the generator labels of its two responses
swapped. If neither role treats the model's own response differently, the swap
does not change the distribution of a contrast between self and cross.

Standard library only.
"""
import argparse
import collections
import json
import random
from pathlib import Path

MODELS = ("llama-3.1-8b-instruct", "qwen3-8b")
EXTRACTORS = ("veriscore",) + MODELS
SHORT = {"veriscore": "VeriScore", "llama-3.1-8b-instruct": "Llama", "qwen3-8b": "Qwen"}
ALIGNMENT = Path("results/alignment")
VERDICTS = Path("results/verdicts")
SEED = 595
# name, condition folder, file, the verdict that means "true", and the model if it is one of the generators
VERIFIERS = (
    ("Llama, no evidence", "noevidence", "llama-3.1-8b-instruct.jsonl", "true", MODELS[0]),
    ("Qwen, no evidence", "noevidence", "qwen3-8b.jsonl", "true", MODELS[1]),
    ("Llama, evidence", "evidence", "llama-3.1-8b-instruct.jsonl", "true", MODELS[0]),
    ("Qwen, evidence", "evidence", "qwen3-8b.jsonl", "true", MODELS[1]),
    ("VeriScore verifier, evidence", "veriscore", "llama3-claim-verifier.jsonl", "supported", None),
)
FATES = ("lost", "missed", "caught")


def read_jsonl(path):
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def prompt_of(response_id):
    return response_id.rsplit("-", 1)[1]


def percent(value, signed=False):
    return "n/a" if value is None else f"{100 * value:{'+' if signed else ''}.1f}"


def interval(values, signed=False):
    values = sorted(value for value in values if value is not None)
    if not values:
        return "n/a"
    return f"[{percent(values[int(0.025 * len(values))], signed)}, {percent(values[int(0.975 * len(values)) - 1], signed)}]"


def row(*cells):
    print("| " + " | ".join(str(cell) for cell in cells) + " |")


def ratio(count, total):
    return count / total if total else None


def minus(first, second):
    return None if None in (first, second) else first - second


def mean(values):
    return None if None in values else sum(values) / len(values)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--resamples", type=int, default=10000)
    parser.add_argument("--permutations", type=int, default=10000)
    args = parser.parse_args()
    rng = random.Random(SEED)

    spans, labels = {}, {}
    for extractor in EXTRACTORS:
        name = "new" if extractor == "veriscore" else f"new_{extractor}"
        spans[extractor] = read_jsonl(ALIGNMENT / f"{name}_spans.jsonl")
        labels[extractor] = read_jsonl(ALIGNMENT / f"{name}_claims.jsonl")
    prompts = sorted({prompt_of(span["response_id"]) for span in spans["veriscore"]})
    samples = [rng.choices(prompts, k=len(prompts)) for _ in range(args.resamples)]
    shuffles = [[prompt if rng.random() < 0.5 else (prompt, "swapped") for prompt in prompts]
                for _ in range(args.permutations)]
    other = {MODELS[0]: MODELS[1], MODELS[1]: MODELS[0]}

    def with_swaps(table):
        """Add, under (prompt, "swapped"), each prompt's counts with the generator labels of its two responses exchanged."""
        for prompt in list(table):
            table[prompt, "swapped"] = collections.Counter(
                {(other[key[0]], *key[1:]): count for key, count in table[prompt].items()})
        return table

    # For each extractor and verifier: per prompt, counts of what became of the spans and of the claims.
    # fate[extractor, verifier][prompt][generator, fate]; claim[extractor, verifier][prompt][generator, label, called true]
    fate, claim, settings = {}, {}, []
    for extractor in EXTRACTORS:
        for name, condition, file, true_word, model in VERIFIERS:
            folder = VERDICTS if extractor == "veriscore" else VERDICTS / f"claims_{extractor}"
            path = folder / condition / file
            if not path.exists():
                continue
            called_true = {(r["response_id"], r["claim_index"]): r["verdict"] == true_word for r in read_jsonl(path)}
            if any((label["response_id"], label["claim_index"]) not in called_true for label in labels[extractor]):
                continue
            fates = collections.defaultdict(collections.Counter)
            for span in spans[extractor]:
                keys = [(span["response_id"], index) for index in span["claims"]]
                what = "lost" if not keys else "missed" if all(called_true[key] for key in keys) else "caught"
                fates[prompt_of(span["response_id"])][span["generator"], what] += 1
            claims = collections.defaultdict(collections.Counter)
            for label in labels[extractor]:
                key = (label["response_id"], label["claim_index"])
                claims[prompt_of(label["response_id"])][label["generator"], label["label"], called_true[key]] += 1
            fate[extractor, name], claim[extractor, name] = with_swaps(fates), with_swaps(claims)
            settings.append((extractor, name, model))

    def total(table, names):
        counts = collections.Counter()
        for prompt in names:
            counts.update(table[prompt])
        return counts

    def resampled(statistic):
        return [statistic(sample) for sample in samples]

    def p_value(statistic):
        observed = statistic(prompts)
        extreme = sum(abs(statistic(shuffle)) >= abs(observed) - 1e-12 for shuffle in shuffles)
        return f"{(1 + extreme) / (1 + len(shuffles)):.4f}"

    def fate_share(setting, what, generator=None):
        def statistic(names):
            counts = total(fate[setting], names)
            chosen = [g for g in MODELS if generator in (None, g)]
            return ratio(sum(counts[g, what] for g in chosen), sum(counts[g, f] for g in chosen for f in FATES))
        return statistic

    def rate(setting, label, called, generator=None):
        """Share of the claims with this label that the verifier calls `called`."""
        def statistic(names):
            counts = total(claim[setting], names)
            chosen = [g for g in MODELS if generator in (None, g)]
            return ratio(sum(counts[g, label, called] for g in chosen),
                         sum(counts[g, label, value] for g in chosen for value in (True, False)))
        return statistic

    print("# E3 with three extractors")
    print(f"\n{len(spans['veriscore'])} marked error spans in {len({s['response_id'] for s in labels['veriscore']})} "
          f"responses to {len(prompts)} prompts. Shares are in percent and differences in percentage points. "
          f"{args.resamples} bootstrap resamples and {args.permutations} permutations of the prompts, seed {SEED}.")

    print("\n## 1. What becomes of a marked error\n")
    row("Extractor", "Verifier", "Claims", "Lost in extraction", "Missed in verification", "Caught", "95% interval of caught",
        "Caught, Llama's responses", "Caught, Qwen's responses")
    row("---", "---", *["---:"] * 7)
    for extractor, name, model in settings:
        setting = (extractor, name)
        row(SHORT[extractor], name, len(labels[extractor]),
            *[percent(fate_share(setting, what)(prompts)) for what in FATES],
            interval(resampled(fate_share(setting, "caught"))),
            *[percent(fate_share(setting, "caught", generator)(prompts)) for generator in MODELS])

    print("\n## 2. A generator as the extractor minus VeriScore's extractor\n")
    print("For the same verifier and the same marked errors.\n")
    row("Extractor", "Verifier", "Lost in extraction", "Missed in verification", "Caught", "95% interval of caught")
    row("---", "---", *["---:"] * 4)
    for extractor, name, model in settings:
        if extractor == "veriscore" or ("veriscore", name) not in fate:
            continue

        def difference(what, extractor=extractor, name=name):
            return lambda names: minus(fate_share((extractor, name), what)(names), fate_share(("veriscore", name), what)(names))
        row(SHORT[extractor], name, *[percent(difference(what)(prompts), signed=True) for what in FATES],
            interval(resampled(difference("caught")), signed=True))

    print("\n## 3. The verifiers on each extractor's claims\n")
    row("Extractor", "Verifier", "False claims", "True claims", "Miss rate", "95% interval", "False-alarm rate", "95% interval")
    row("---", "---", *["---:"] * 6)
    for extractor, name, model in settings:
        setting = (extractor, name)
        counts = collections.Counter(label["label"] for label in labels[extractor])
        row(SHORT[extractor], name, counts["false"], counts["true"],
            percent(rate(setting, "false", True)(prompts)), interval(resampled(rate(setting, "false", True))),
            percent(rate(setting, "true", False)(prompts)), interval(resampled(rate(setting, "true", False))))

    print("\nSelf minus cross in the miss rate: the mean of the two cells in which a model verifies claims from its own "
          "responses minus the mean of the two other cells. The rows of VeriScore's extractor repeat e2_stats.md; "
          "their intervals and p-values can differ from it in the last digit, because the resamples are drawn "
          "separately.\n")
    row("Extractor", "Condition", "Self minus cross", "95% interval", "p")
    row("---", "---", "---:", "---:", "---:")
    for extractor in EXTRACTORS:
        for condition in ("no evidence", "evidence"):
            names = {model: f"{SHORT[model]}, {condition}" for model in MODELS}
            if any((extractor, name) not in claim for name in names.values()):
                continue

            def self_minus_cross(sample, extractor=extractor, names=names):
                cells = {(verifier, generator): rate((extractor, names[verifier]), "false", True, generator)(sample)
                         for verifier in MODELS for generator in MODELS}
                return minus(mean([cells[m, m] for m in MODELS]),
                             mean([cells[a, b] for a in MODELS for b in MODELS if a != b]))
            row(SHORT[extractor], condition, percent(self_minus_cross(prompts), signed=True),
                interval(resampled(self_minus_cross), signed=True), p_value(self_minus_cross))

    print("\n## 4. One model in every role, no evidence\n")
    names = {model: f"{SHORT[model]}, no evidence" for model in MODELS}
    if all((extractor, names[verifier]) in fate for extractor in MODELS for verifier in MODELS):
        def caught(generator, extractor, verifier):
            return fate_share((extractor, names[verifier]), "caught", generator)

        row("Responses of", "Extractor", "Verifier", "Roles of the generator", "Lost in extraction", "Missed in verification",
            "Caught", "95% interval of caught")
        row("---", "---", "---", "---", *["---:"] * 4)
        for generator in MODELS:
            for extractor in MODELS:
                for verifier in MODELS:
                    roles = " and ".join(role for role, model in (("extractor", extractor), ("verifier", verifier))
                                         if model == generator) or "neither"
                    setting = (extractor, names[verifier])
                    row(SHORT[generator], SHORT[extractor], SHORT[verifier], roles,
                        *[percent(fate_share(setting, what, generator)(prompts)) for what in FATES],
                        interval(resampled(caught(generator, extractor, verifier))))

        def own_extractor(sample):
            return mean([minus(caught(g, g, v)(sample), caught(g, other[g], v)(sample)) for g in MODELS for v in MODELS])

        def own_verifier(sample):
            return mean([minus(caught(g, e, g)(sample), caught(g, e, other[g])(sample)) for g in MODELS for e in MODELS])

        def own_both(sample):
            return mean([minus(caught(g, g, g)(sample), caught(g, other[g], other[g])(sample)) for g in MODELS])
        print("\nDifferences in the share of marked errors caught. Each is a mean over the two generators and over the "
              "role that is not named, so it does not depend on which model extracts or verifies better overall.\n")
        row("Contrast", "Difference in caught", "95% interval", "p")
        row("---", "---:", "---:", "---:")
        for label, statistic in (
                ("The extractor is the generator, minus the extractor is the other model", own_extractor),
                ("The verifier is the generator, minus the verifier is the other model", own_verifier),
                ("The generator in both roles, minus the other model in both roles", own_both)):
            row(label, percent(statistic(prompts), signed=True), interval(resampled(statistic), signed=True),
                p_value(statistic))
    else:
        print("Not every generator has verified every generator's claims without evidence.")

    print("\n## 5. The factuality score\n")
    print("The share of a generator's claims that the annotation calls true, and that the verifier calls true. "
          "The gap is the score of Llama's claims minus the score of Qwen's.\n")

    def score(setting, generator, reported):
        def statistic(names):
            counts = total(claim[setting], names)
            cells = [(label, called) for label in ("true", "false") for called in (True, False)]
            kept = [cell for cell in cells if (cell[1] if reported else cell[0] == "true")]
            return ratio(sum(counts[generator, *cell] for cell in kept), sum(counts[generator, *cell] for cell in cells))
        return statistic

    def gap(setting, reported):
        return lambda names: minus(score(setting, MODELS[0], reported)(names), score(setting, MODELS[1], reported)(names))

    row("Extractor", "Verifier", "Annotated true, Llama / Qwen", "Called true, Llama / Qwen",
        "Reported minus annotated, Llama / Qwen", "Annotated gap", "Reported gap", "95% interval of the reported gap",
        "Reported gap minus annotated gap", "95% interval")
    row("---", "---", *["---:"] * 8)
    for extractor, name, model in settings:
        setting = (extractor, name)
        annotated = [score(setting, generator, False)(prompts) for generator in MODELS]
        reported = [score(setting, generator, True)(prompts) for generator in MODELS]

        def shrinkage(names, setting=setting):
            return minus(gap(setting, True)(names), gap(setting, False)(names))
        row(SHORT[extractor], name, " / ".join(percent(value) for value in annotated),
            " / ".join(percent(value) for value in reported),
            " / ".join(percent(r - a, signed=True) for a, r in zip(annotated, reported)),
            percent(gap(setting, False)(prompts), signed=True), percent(gap(setting, True)(prompts), signed=True),
            interval(resampled(gap(setting, True)), signed=True),
            percent(shrinkage(prompts), signed=True), interval(resampled(shrinkage), signed=True))

if __name__ == "__main__":
    main()

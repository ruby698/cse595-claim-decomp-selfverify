#!/usr/bin/env python3
"""E1 with three extractors on our responses, as Markdown tables.

    python src/extractor_table.py

VeriScore's fine-tuned extractor is compared with the two generators used as
extractors by VeriScore's prompt (src/extract_mlx.py). All three read the same
70 responses, split into the same sentences, and are judged against the same
1,252 marked error spans (src/align.py, with --extractor for the generators).

1. What each extractor wrote: sentences left without a claim, claims, and
   their length. For the generators also the share of answers that are not in
   the format of the prompt's examples (a list of "- " lines, or "No
   verifiable claim.").
2. The share of marked error spans that no claim states, by extractor and by
   the generator of the response. A generator extracts from its own responses
   ("self") or from the other generator's ("cross").
3. Differences: each generator against VeriScore's extractor on the same
   spans, and self against cross.
4. The same share by type of error and by length of the span.
5. How the extractors overlap: what the generators do with the spans that
   VeriScore's extractor drops.
6. The share of table 2 by the word rules of src/align.py alone, without the
   pairs that were decided by reading: a span counts as kept only if the rules
   accept a claim (strict), or also if they raise one for review (lenient).
   This shows how much of the comparison rests on the reading.

Every interval is a 95% percentile bootstrap interval over prompts; a prompt
has one response of each generator.

Standard library only.
"""
import argparse
import collections
import json
import random
from pathlib import Path

from align import SHORT, TYPES, align, content_words, load_new

CLAIMS = Path("results/claims")
ALIGNMENT = Path("results/alignment")
MODELS = ("llama-3.1-8b-instruct", "qwen3-8b")
SHORT_NAME = {"veriscore": "VeriScore", "llama-3.1-8b-instruct": "Llama", "qwen3-8b": "Qwen"}
EXTRACTORS = ("veriscore",) + MODELS
NO_CLAIM = "No verifiable claim."
SEED = 595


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


def in_format(output):
    """True if the answer is "No verifiable claim." or nothing but list lines."""
    lines = [line.strip() for line in output.strip().split("\n") if line.strip()]
    return output.strip() == NO_CLAIM or (bool(lines) and all(line.startswith("- ") for line in lines))


def dropped_share(spans, extractor):
    return sum(span[extractor] for span in spans) / len(spans) if spans else None


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--resamples", type=int, default=10000)
    args = parser.parse_args()
    rng = random.Random(SEED)

    records = {extractor: read_jsonl(CLAIMS / extractor / "new.jsonl") for extractor in EXTRACTORS}
    # One row per marked span, with whether each extractor dropped it.
    spans = {}
    for extractor in EXTRACTORS:
        name = "new" if extractor == "veriscore" else f"new_{extractor}"
        for span in read_jsonl(ALIGNMENT / f"{name}_spans.jsonl"):
            key = (span["response_id"], span["annotator"], span["span_index"])
            entry = spans.setdefault(key, {field: span[field] for field in ("response_id", "generator", "type", "text")})
            entry[extractor] = span["status"] != "kept"
    spans = list(spans.values())
    if any(extractor not in span for span in spans for extractor in EXTRACTORS):
        raise SystemExit("the three alignments do not have the same spans; run src/align.py for each extractor")
    by_prompt = collections.defaultdict(list)
    for span in spans:
        by_prompt[prompt_of(span["response_id"])].append(span)
    prompts = sorted(by_prompt)
    samples = [rng.choices(prompts, k=len(prompts)) for _ in range(args.resamples)]

    def resampled(statistic):
        return [statistic([span for prompt in sample for span in by_prompt[prompt]]) for sample in samples]

    print("# E1: three extractors on our responses")
    print(f"\n{len(spans)} marked error spans in {len({span['response_id'] for span in spans})} responses to "
          f"{len(prompts)} prompts. Shares are in percent and differences in percentage points. "
          f"{args.resamples} bootstrap resamples of the prompts, seed {SEED}.")

    print("\n## 1. What each extractor wrote\n")
    row("Extractor", "Responses of", "Sentences", "Without a claim", "Claims", "Claims per sentence",
        "Words per claim", "Answers not in the format")
    row("---", "---", *["---:"] * 6)
    for extractor in EXTRACTORS:
        for generator in MODELS:
            rows = [record for record in records[extractor] if record["generator"] == generator]
            sentences = sum(len(record["sentences"]) for record in rows)
            empty = sum(not claims for record in rows for claims in record["claims"])
            claims = [claim for record in rows for claim in record["all_claims"]]
            outputs = [output for record in rows for output in record.get("outputs", [])]
            off = percent(sum(not in_format(output) for output in outputs) / len(outputs)) if outputs else "n/a"
            row(SHORT_NAME[extractor], SHORT_NAME[generator], sentences, percent(empty / sentences), len(claims),
                f"{len(claims) / sentences:.2f}", f"{sum(len(claim.split()) for claim in claims) / len(claims):.1f}", off)

    print("\n## 2. Marked errors that no claim states\n")
    row("Extractor", "Responses of", "", "Error spans", "Dropped", "95% interval")
    row("---", "---", "---", *["---:"] * 3)
    for extractor in EXTRACTORS:
        for generator in (None,) + MODELS:
            def statistic(sample, generator=generator, extractor=extractor):
                return dropped_share([span for span in sample if generator in (None, span["generator"])], extractor)
            kind = "" if generator is None or extractor == "veriscore" else "self" if generator == extractor else "cross"
            row(SHORT_NAME[extractor], "both" if generator is None else SHORT_NAME[generator], kind,
                sum(generator in (None, span["generator"]) for span in spans), percent(statistic(spans)),
                interval(resampled(statistic)))

    print("\n## 3. Differences\n")
    row("Comparison", "Difference in dropped share", "95% interval")
    row("---", "---:", "---:")
    for extractor in MODELS:
        def statistic(sample, extractor=extractor):
            return dropped_share(sample, extractor) - dropped_share(sample, "veriscore") if sample else None
        row(f"{SHORT_NAME[extractor]} as extractor minus VeriScore's extractor, all spans",
            percent(statistic(spans), signed=True), interval(resampled(statistic), signed=True))
    for generator in MODELS:
        def statistic(sample, generator=generator):
            rows = [span for span in sample if span["generator"] == generator]
            return dropped_share(rows, generator) - dropped_share(rows, "veriscore") if rows else None
        row(f"{SHORT_NAME[generator]} on its own responses minus VeriScore's extractor on them",
            percent(statistic(spans), signed=True), interval(resampled(statistic), signed=True))

    def self_minus_cross(sample):
        cells = {}
        for extractor in MODELS:
            for generator in MODELS:
                cells[extractor, generator] = dropped_share(
                    [span for span in sample if span["generator"] == generator], extractor)
        if None in cells.values():
            return None
        own = sum(cells[model, model] for model in MODELS) / 2
        other = sum(cells[a, b] for a in MODELS for b in MODELS if a != b) / 2
        return own - other
    row("Self minus cross: mean of the two own-response cells minus mean of the two other-response cells",
        percent(self_minus_cross(spans), signed=True), interval(resampled(self_minus_cross), signed=True))

    def between_generators(sample):
        return dropped_share(sample, MODELS[0]) - dropped_share(sample, MODELS[1]) if sample else None
    row(f"{SHORT_NAME[MODELS[0]]} as extractor minus {SHORT_NAME[MODELS[1]]} as extractor, all spans",
        percent(between_generators(spans), signed=True), interval(resampled(between_generators), signed=True))

    print("\n## 4. Dropped, by type of error and by length of the span\n")
    print(f"A span is a detail if it has at most {SHORT} content words (a name, a number, a date) and a statement otherwise.\n")
    row("Spans", "Error spans", *[f"Dropped, {SHORT_NAME[extractor]}" for extractor in EXTRACTORS])
    row("---", *["---:"] * (1 + len(EXTRACTORS)))
    groups = [(kind, [span for span in spans if span["type"] == kind]) for kind in TYPES]
    groups += [("detail", [span for span in spans if len(content_words(span["text"])) <= SHORT]),
               ("statement", [span for span in spans if len(content_words(span["text"])) > SHORT])]
    for name, rows in groups:
        row(name, len(rows), *[percent(dropped_share(rows, extractor)) for extractor in EXTRACTORS])

    print("\n## 5. Overlap\n")
    row("Spans", "Count", "Share of all spans")
    row("---", "---:", "---:")
    counts = collections.Counter(tuple(span[extractor] for extractor in EXTRACTORS) for span in spans)
    lost_by_veriscore = sum(count for pattern, count in counts.items() if pattern[0])
    lines = [
        ("Dropped by all three extractors", counts[True, True, True]),
        ("Dropped by VeriScore's extractor only", counts[True, False, False]),
        ("Dropped by VeriScore's extractor and kept by at least one generator",
         lost_by_veriscore - counts[True, True, True]),
        ("Kept by VeriScore's extractor and dropped by at least one generator",
         sum(count for pattern, count in counts.items() if not pattern[0] and any(pattern[1:]))),
        ("Kept by all three extractors", counts[False, False, False]),
    ]
    for name, count in lines:
        row(name, count, percent(count / len(spans)))

    print("\n## 6. Dropped, by the word rules alone\n")
    print("Without the pairs that were decided by reading. Strict: a span is kept only if the rules accept a claim. "
          "Lenient: also if they raise a claim for review.\n")
    row("Extractor", "Dropped, strict rule", "Dropped, as reviewed (table 2)", "Dropped, lenient rule")
    row("---", *["---:"] * 3)
    annotations = load_new()
    for extractor in EXTRACTORS:
        rule_rows = []
        for record in records[extractor]:
            if record["response_id"] in annotations:
                rule_rows += align(record, annotations[record["response_id"]], {}, labels_used=False)[1]
        row(SHORT_NAME[extractor], percent(sum(not r["claims"] for r in rule_rows) / len(rule_rows)),
            percent(dropped_share(spans, extractor)),
            percent(sum(not (r["claims"] or r["unsure"]) for r in rule_rows) / len(rule_rows)))


if __name__ == "__main__":
    main()

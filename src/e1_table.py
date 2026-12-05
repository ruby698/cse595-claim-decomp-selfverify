#!/usr/bin/env python3
"""Tables for the decomposition experiment (E1), as Markdown: what the extractor did with the marked errors.

    python src/e1_table.py                # the FAVA responses
    python src/e1_table.py --source new   # our annotated responses

Reads results/alignment/<source>_spans.jsonl, which src/align.py writes. Every
error span is kept (some claim states the error), corrected (no claim states
it, but one states the annotator's correction instead), or dropped (neither).

The first table counts spans and then errors. Spans of different annotators
that overlap in the response are one error, and the error is kept if any of
its spans is kept. The other tables count spans. A span is a "detail" if it
has at most three content words (a name, a number, a date) and a "statement"
otherwise.

Intervals are 95% percentile bootstrap intervals over responses, for the share
that was dropped.

Standard library only.
"""
import argparse
import collections
import json
import random
from pathlib import Path

from align import SHORT, TYPES, content_words

SPANS = Path("results/alignment")
STATUSES = ("kept", "corrected", "dropped")
SEED = 595


def errors(spans):
    """Merge overlapping spans within a response; each group takes the best status of its spans."""
    merged = []
    by_response = collections.defaultdict(list)
    for span in spans:
        by_response[span["response_id"]].append(span)
    for response_id, rows in by_response.items():
        group, group_end = [], -1
        for span in sorted(rows, key=lambda row: (row["start"], row["end"])) + [None]:
            if group and (span is None or span["start"] >= group_end):
                status = min((row["status"] for row in group), key=STATUSES.index)
                merged.append({"response_id": response_id, "status": status})
                group, group_end = [], -1
            if span is not None:
                group.append(span)
                group_end = max(group_end, span["end"])
    return merged


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--source", default="fava", choices=("fava", "new"))
    parser.add_argument("--resamples", type=int, default=10000)
    args = parser.parse_args()

    spans = [json.loads(line) for line in (SPANS / f"{args.source}_spans.jsonl").open(encoding="utf-8")]
    responses = sorted({span["response_id"] for span in spans})
    rng = random.Random(SEED)
    samples = [collections.Counter(rng.choices(responses, k=len(responses))) for _ in range(args.resamples)]

    def row(label, items):
        counts = collections.Counter(item["status"] for item in items)
        per_response = collections.defaultdict(lambda: [0, 0])
        for item in items:
            per_response[item["response_id"]][0] += 1
            per_response[item["response_id"]][1] += item["status"] == "dropped"
        shares = []
        for sample in samples:
            total = sum(times * per_response[response][0] for response, times in sample.items() if response in per_response)
            dropped = sum(times * per_response[response][1] for response, times in sample.items() if response in per_response)
            if total:
                shares.append(dropped / total)
        shares.sort()
        low, high = shares[int(0.025 * len(shares))], shares[int(0.975 * len(shares)) - 1]
        cells = [label, len(items)] + [f"{100 * counts[status] / len(items):.1f}" for status in STATUSES]
        print("| " + " | ".join(map(str, cells)) + f" | [{100 * low:.1f}, {100 * high:.1f}] |")

    def table(title, first_column, rows):
        print(f"\n## {title}\n")
        print(f"| {first_column} | N | Kept | Corrected | Dropped | 95% interval of dropped |")
        print("| --- | ---: | ---: | ---: | ---: | ---: |")
        for label, items in rows:
            if items:
                row(label, items)

    annotations = len({(span["response_id"], span["annotator"]) for span in spans})
    print(f"# E1: what the extractor did with the marked errors, {args.source}")
    print(f"\n{len(spans)} error spans in {len(responses)} responses, from {annotations} annotations. "
          f"Shares are in percent. {args.resamples} bootstrap resamples of the responses, seed {SEED}.")

    table("1. All errors", "Unit", [("Spans", spans), ("Errors (overlapping spans merged)", errors(spans))])
    table("2. By error type", "Error type", [(kind, [span for span in spans if span["type"] == kind]) for kind in TYPES])
    details = [span for span in spans if len(content_words(span["text"])) <= SHORT]
    statements = [span for span in spans if len(content_words(span["text"])) > SHORT]
    table("3. By span length", "Span", [("Detail (at most 3 content words)", details), ("Statement", statements)])
    generators = sorted({span["generator"] for span in spans})
    table("4. By generator", "Generator",
          [(generator, [span for span in spans if span["generator"] == generator]) for generator in generators])


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Does the extractor drop wrong information more often than correct information?

    python src/retention_table.py

E1 says how often a marked error is missing from the claims. That number
means little without the same number for information that is not wrong. This
script compares the two for one kind of detail that can be found by a pattern
in both: numbers (years, dates, counts, measurements).

- A wrong number is a number inside a short error span (at most three content
  words) that an annotator marked.
- An unmarked number is a number that no error span of any annotator touches.
  In our responses unmarked text was checked and found correct
  (annotation/README.md). In FAVA it is text in which no annotator marked an
  error.

Three kinds of number are left out of both groups: numbers that only count
the items of a list ("1.", "2)"); numbers in formulas and code blocks; and a
decimal number directly followed by a full stop, which in FAVA's text, where
the line breaks are lost, is usually a number run together with the next list
number ("2019.2. Sports").

Whether a number is kept is first decided by the word rules of src/align.py,
in the same way for both groups:

- strict: a claim that the rules accept (it has the number and is about the
  same place in the response);
- lenient: strict, or a claim that the rules would raise for review (for
  example a claim that has the number and another word of its sentence or
  table row, listed anywhere in the response).

For the wrong numbers we know what a reader decided
(results/alignment/<source>_spans.jsonl), and table 1 compares the two rules
with that decision: a number that the strict rule keeps was kept, a number
that the lenient rule drops was almost always dropped, and the numbers between
the two rules were open. The unmarked numbers between the two rules were
therefore read as well, and so were the few that the lenient rule drops
although some claim has the number, as for the error spans (src/align.py).
The decisions are in results/alignment/retention_review.jsonl. "Reviewed" in
table 2 is the reader's decision for both groups. The intervals are 95%
percentile bootstrap intervals over responses.

Standard library only.
"""
import argparse
import collections
import json
import random
import re
from pathlib import Path

from align import CLAIMS, FAVA, SHORT, align, content_words, load_new

ALIGNMENT = Path("results/alignment")
NUMBER = re.compile(r"(?<![\w.,])\d[\d,]*(?:\.\d+)?(?![\w])")
LIST_NUMBER = re.compile(r"\d{1,2}[.)](?=\s|[A-Z*\"]|$)")
RUN_TOGETHER = re.compile(r"\d[\d,]*\.\d+\.(?=\s|[A-Z*\"]|$)")
FORMULA_OR_CODE = re.compile(r"\$\$.*?\$\$|```.*?```|\\\[.*?\\\]", re.S)
REVIEW = ALIGNMENT / "retention_review.jsonl"
MARGIN = 3   # characters around an error span in which a number does not count as unmarked
SEED = 595
SOURCES = (("fava", "FAVA"), ("new", "Our responses"))


def read_jsonl(path):
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def numbers(text):
    """The (start, end) of every number in the text, except the kinds that are left out."""
    blocks = [match.span() for match in FORMULA_OR_CODE.finditer(text)]
    found = []
    for match in NUMBER.finditer(text):
        end = match.end()
        while text[end - 1] in ".,":   # a full stop or comma after the number is not part of it
            end -= 1
        if LIST_NUMBER.match(text, match.start()) or RUN_TOGETHER.match(text, match.start()) \
                or any(a <= match.start() < b for a, b in blocks):
            continue
        found.append((match.start(), end))
    return found


def marked_spans(source, records):
    """For each response: every (start, end) that any annotator marked, also spans the alignment leaves out."""
    marked = collections.defaultdict(list)
    if source == "new":
        for response_id, annotations in load_new().items():
            for annotation in annotations.values():
                marked[response_id] += [(span["start"], span["end"]) for span in annotation["spans"]]
        return marked, set(records)
    usable = set(records)
    for row in read_jsonl(FAVA):
        if row["response_id"] not in records:
            continue
        if row["response"] != records[row["response_id"]]["response"]:
            usable.discard(row["response_id"])   # offsets of this record do not fit the text of the claims
        marked[row["response_id"]] += [(span["start"], span["end"]) for span in row["spans"]]
    return marked, usable


def tokens(source):
    """One row per number: response, generator, group, and whether it is kept by each rule."""
    records = {record["response_id"]: record for record in read_jsonl(CLAIMS / f"{source}.jsonl")}
    aligned = {row["response_id"] for row in read_jsonl(ALIGNMENT / f"{source}_claims.jsonl")}
    records = {response_id: record for response_id, record in records.items() if response_id in aligned}
    marked, usable = marked_spans(source, records)
    reviewed = collections.defaultdict(list)   # response -> the short error spans with a digit, as reviewed
    for span in read_jsonl(ALIGNMENT / f"{source}_spans.jsonl"):
        if len(content_words(span["text"])) <= SHORT and re.search(r"\d", span["text"]):
            reviewed[span["response_id"]].append(span)

    decided = {(row["response_id"], row["start"], row["end"]): row["kept"]
               for row in (read_jsonl(REVIEW) if REVIEW.exists() else []) if row["source"] == source}
    rows = []
    for response_id in sorted(usable):
        record = records[response_id]
        text = record["response"]
        pseudo = {"wrong": {"spans": []}, "unmarked": {"spans": []}}
        truth = []
        for start, end in numbers(text):
            inside = [span for span in reviewed[response_id] if span["start"] <= start and end <= span["end"]]
            near = any(a - MARGIN < end and start < b + MARGIN for a, b in marked[response_id])
            if inside:
                group = "wrong"
                truth.append(any(span["status"] == "kept" for span in inside))
            elif not near:
                group = "unmarked"
            else:
                continue   # inside a long error span, or next to a span: neither group
            pseudo[group]["spans"].append({"type": "entity", "start": start, "end": end,
                                           "text": text[start:end], "correction": None})
        _, span_rows, _ = align(record, pseudo, {}, labels_used=False)
        wrong_seen = 0
        for row in span_rows:   # align() goes through the annotators in sorted order: unmarked, then wrong
            entry = {"response_id": response_id, "generator": record["generator"], "group": row["annotator"],
                     "text": row["text"], "strict": bool(row["claims"]), "lenient": bool(row["claims"] or row["unsure"])}
            key = (response_id, row["start"], row["end"])
            if row["annotator"] == "wrong":
                entry["reviewed"] = truth[wrong_seen]
                wrong_seen += 1
            elif key in decided:   # a reader's decision
                entry["reviewed"] = decided[key]
            elif entry["strict"] or not entry["lenient"]:
                entry["reviewed"] = entry["strict"]
            else:   # between the two rules and not read yet
                entry["reviewed"] = None
            rows.append(entry)
    return rows


def share(rows, key):
    rows = [row for row in rows if row[key] is not None]
    return sum(not row[key] for row in rows) / len(rows) if rows else None


def percent(value, signed=False):
    return "n/a" if value is None else f"{100 * value:{'+' if signed else ''}.1f}"


def interval(values, signed=False):
    values = sorted(value for value in values if value is not None)
    if not values:
        return "n/a"
    return f"[{percent(values[int(0.025 * len(values))], signed)}, {percent(values[int(0.975 * len(values)) - 1], signed)}]"


def row(*cells):
    print("| " + " | ".join(str(cell) for cell in cells) + " |")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--resamples", type=int, default=10000)
    args = parser.parse_args()
    rng = random.Random(SEED)
    data = {source: tokens(source) for source, _ in SOURCES}

    print("# E1: are wrong numbers dropped more often than other numbers?")
    print(f"\nShares are in percent and differences in percentage points. {args.resamples} bootstrap "
          f"resamples of the responses, seed {SEED}.")

    print("\n## 1. The automatic rules against the reviewed decision, on the wrong numbers\n")
    row("Data", "Wrong numbers", "Dropped, reviewed", "Dropped, strict rule", "Dropped, lenient rule",
        "Lenient rule agrees with the review")
    row("---", *["---:"] * 5)
    for source, name in SOURCES:
        wrong = [entry for entry in data[source] if entry["group"] == "wrong"]
        agree = sum(entry["lenient"] == entry["reviewed"] for entry in wrong) / len(wrong)
        row(name, len(wrong), percent(share(wrong, "reviewed")), percent(share(wrong, "strict")),
            percent(share(wrong, "lenient")), percent(agree))

    undecided = sum(entry["reviewed"] is None for entries in data.values() for entry in entries)
    if undecided:
        print(f"\n{undecided} unmarked numbers between the two rules have no decision in {REVIEW} and are left out of \"reviewed\".")
    print("\n## 2. Wrong numbers against unmarked numbers\n")
    row("Data", "Rule", "Wrong numbers", "Dropped", "Unmarked numbers", "Dropped", "Wrong minus unmarked", "95% interval")
    row("---", "---", *["---:"] * 6)
    parts = [(source, name, None) for source, name in SOURCES]
    parts += [("new", f"Our responses, {generator}", generator)
              for generator in sorted({entry["generator"] for entry in data["new"]})]
    for source, name, generator in parts:
        entries = [entry for entry in data[source] if generator in (None, entry["generator"])]
        by_response = collections.defaultdict(list)
        for entry in entries:
            by_response[entry["response_id"]].append(entry)
        responses = sorted(by_response)
        for rule in ("reviewed", "lenient", "strict"):
            def difference(names):
                sample = [entry for response_id in names for entry in by_response[response_id]]
                wrong = share([entry for entry in sample if entry["group"] == "wrong"], rule)
                unmarked = share([entry for entry in sample if entry["group"] == "unmarked"], rule)
                return None if None in (wrong, unmarked) else wrong - unmarked
            wrong = [entry for entry in entries if entry["group"] == "wrong"]
            unmarked = [entry for entry in entries if entry["group"] == "unmarked"]
            resampled = [difference(rng.choices(responses, k=len(responses))) for _ in range(args.resamples)]
            row(name, rule, len(wrong), percent(share(wrong, rule)), len(unmarked), percent(share(unmarked, rule)),
                percent(difference(responses), signed=True), interval(resampled, signed=True))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Map the extracted claims of our responses to the annotated error spans.

    python src/align.py                 # write results/alignment/
    python src/align.py --show-unsure   # print the pairs that the rules could not settle

Reads annotation/labels/*.jsonl and results/claims/veriscore/new.jsonl, and
writes two files for the responses that have labels:

    results/alignment/new_claims.jsonl   one line per claim: true or false, and why
    results/alignment/new_spans.jsonl    one line per error span: kept, corrected, or dropped

A claim "carries" a span when it states the marked error. A claim is false for
an annotator if it carries at least one of that annotator's spans, and `label`
is false if it is false for any annotator. A span is kept if some claim carries
it, corrected if no claim carries it but one states the annotator's correction
instead, and dropped otherwise.

The rules compare words, so they cannot read meaning. Each span is compared
with the claims listed under its own sentence and the two sentences next to it:

- Short span (at most 3 content words, typically a wrong name or number):
  carried if the claim contains all of its words and is about the same place
  in the response.
- Long span (a whole statement): carried if at least half of the claim's
  content comes from the span, or the claim repeats at least three quarters
  of the span and is about the same place.

"The same place" matters in Markdown, where one extracted sentence can hold a
whole list or several table rows. The place of a span is its sentence; in a
list it is the span's line with the headings and parent items above it; in a
table it is the row. A claim is about another place if its remaining words
point to the text around the place more than to the place itself. Around a
sentence of prose that text is the sentences the claim is listed under; around
a list item or a table row it is the rest of the response.

Words are weighted by how rare they are among the response's claims, so the
subject that every claim repeats counts little.

Pairs near these thresholds are marked `unsure`. A decision for such a pair can
be recorded in results/alignment/review.jsonl, one line per pair:

    {"response_id": ..., "annotator": ..., "span_index": ..., "claim_index": ..., "carried": true}

The file is read if it exists and overrides the rules. Without an entry, an
unsure pair counts as not carried.

Standard library only.
"""
import argparse
import collections
import json
import math
import re
from pathlib import Path

LABELS = Path("annotation/labels")
CLAIMS = Path("results/claims/veriscore/new.jsonl")
OUT = Path("results/alignment")
REVIEW = OUT / "review.jsonl"

WINDOW = 1            # a claim is compared with spans at most this many sentences from where it is listed
SHORT = 3             # a span with at most this many content words is matched word by word
SAME_PLACE = 0.5      # of the claim's other words found near the span, the share found in the span's own place
UNSURE_SAME_PLACE = 0.3
ELSEWHERE = 1.0       # weight of words pointing away from the place that it takes to doubt a match
CLAIM_IN_SPAN = 0.5   # long span: share of the claim's content that lies in the span
SPAN_IN_CLAIM = 0.75  # long span: share of the span's content that the claim repeats
UNSURE_CLAIM_IN_SPAN = 0.25
UNSURE_SPAN_IN_CLAIM = 0.4

STOP = set(
    "a an the of in on at to for by with from as and or but is are was were be been being has have had "
    "do does did it its he she his her him they their them this that these those which who whom whose "
    "what when where there here not no also than then so such into over under about after before during "
    "between through while both each other more most some any all can could would should may might will shall".split()
)


def words(text):
    text = re.sub(r"(?<=\d),(?=\d{3})", "", text.lower().replace("’", "'"))
    return re.findall(r"[^\W_]+", text)


def content_words(text):
    return [w for w in words(text) if w not in STOP and (len(w) > 1 or w.isdigit())]


def same_word(a, b):
    """Equal, or two forms of one word ("infidelity", "infidelitous"). Numbers must be equal."""
    if a == b:
        return True
    if a.isdigit() or b.isdigit():
        return False
    short, long = sorted((a, b), key=len)
    if len(long) - len(short) > 4:
        return False
    if len(short) >= 5 and long.startswith(short):
        return True
    common = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), len(short))
    return common >= 6


def found(word, bag):
    return any(same_word(word, other) for other in bag)


def sentence_bounds(response, sentences):
    bounds, pos = [], 0
    for sentence in sentences:
        start = response.find(sentence, pos)
        if start < 0:
            raise ValueError(f"sentence not found in the response: {sentence[:60]!r}")
        pos = start + len(sentence)
        bounds.append((start, pos))
    return bounds


def parents(lines, index):
    """The lines above lines[index] that give it its subject: less indented items and the nearest heading."""
    def indent(line):
        return len(line) - len(line.lstrip())

    def is_item(line):
        return re.match(r"\s*([-*+]|\d+[.)])\s", line) is not None

    above, level, item = [], indent(lines[index]), is_item(lines[index])
    for line in reversed(lines[max(0, index - 40):index]):
        if not line.strip() or line.lstrip().startswith("|"):
            continue
        if line.lstrip().startswith("#"):
            above.append(line)
            break
        if indent(line) < level:
            above.append(line)
            level, item = indent(line), is_item(line)
        elif item and not is_item(line) and indent(line) == level:
            above.append(line)  # the paragraph that introduces the list
            break
    return above


def compare(span, span_words, place_words, around_words, claim, claim_words, distance, weight):
    """Return (relation, unsure): relation is "carried", "corrected", or None.

    `place_words` are the words of the span's place, and `around_words` those of
    the text around it.
    """
    def share(part, whole):
        total = sum(weight(w) for w in whole)
        return sum(weight(w) for w in whole if found(w, part)) / total if total else 0.0

    other = [w for w in claim_words if not found(w, span_words)]
    here = sum(weight(w) for w in other if found(w, place_words))
    away = sum(weight(w) for w in other if not found(w, place_words) and found(w, around_words))
    same_place = 1.0 if away < ELSEWHERE else here / (here + away)

    if len(span_words) <= SHORT:
        if not span_words:
            # Only function words ("in", "after"): look for the exact phrase, and never be sure.
            phrase = " ".join(words(span["text"]))
            hit = distance == 0 and f" {phrase} " in f" {' '.join(words(claim))} "
            return ("carried" if hit else None), hit
        matched = [w for w in span_words if found(w, claim_words)]
        if len(matched) == len(span_words):
            if same_place >= SAME_PLACE:
                return "carried", False
            return None, same_place >= UNSURE_SAME_PLACE
        correction = content_words(span["correction"] or "")
        outside = [w for w in place_words if not found(w, span_words)]
        if distance == 0 and correction and all(found(w, claim_words) for w in correction) \
                and not all(found(w, outside) for w in correction):
            return "corrected", True
        return None, distance == 0 and len(matched) * 2 >= len(span_words) and len(span_words) > 1

    claim_in_span = share(span_words, claim_words)
    span_in_claim = share(claim_words, span_words)
    if claim_in_span >= CLAIM_IN_SPAN or (span_in_claim >= SPAN_IN_CLAIM and same_place >= SAME_PLACE):
        return "carried", False
    unsure = distance == 0 and (claim_in_span >= UNSURE_CLAIM_IN_SPAN or span_in_claim >= UNSURE_SPAN_IN_CLAIM)
    return None, unsure


def align(record, annotations, review):
    """Return (claim rows, span rows, unsure pairs) for one response."""
    response, claims = record["response"], record["all_claims"]
    bounds = sentence_bounds(response, record["sentences"])
    lines = response.split("\n")
    response_words = set(content_words(response))
    listed = collections.defaultdict(set)  # claim index -> sentences it is listed under
    for sentence, sentence_claims in enumerate(record["claims"]):
        for claim in sentence_claims:
            listed[claims.index(claim)].add(sentence)
    claim_words = [content_words(claim) for claim in claims]
    frequency = collections.Counter(w for bag in claim_words for w in set(bag))

    def weight(word):
        return math.log((len(claims) + 1) / (frequency.get(word, 0) + 1)) + 0.1

    carried_by = collections.defaultdict(lambda: collections.defaultdict(list))  # claim -> annotator -> spans
    corrects = collections.defaultdict(set)
    unsure_claims = set()
    span_rows, unsure_pairs = [], []
    for annotator, annotation in sorted(annotations.items()):
        for span_index, span in enumerate(annotation["spans"]):
            sentences = [i for i, (start, end) in enumerate(bounds) if start < span["end"] and span["start"] < end]
            if not sentences:
                raise ValueError(f"{record['response_id']}: span {span_index} of {annotator} is in no sentence")
            span_words = content_words(span["text"])
            sentence_text = " ".join(record["sentences"][i] for i in sentences)
            line_index = response.count("\n", 0, span["start"])
            line = lines[line_index]
            in_markdown_block = "\n" in sentence_text and "\n" not in span["text"]
            if not in_markdown_block:
                place = sentence_text
            elif line.lstrip().startswith("|"):
                place = line
            else:
                place = " ".join([line] + parents(lines, line_index))
            place_words = content_words(place)
            row = {
                "response_id": record["response_id"], "generator": record["generator"],
                "annotator": annotator, "span_index": span_index,
                **{key: span[key] for key in ("type", "start", "end", "text", "correction")},
                "status": "dropped", "claims": [], "corrected_in": [], "unsure": [],
            }
            for index, claim in enumerate(claims):
                if not claim_words[index]:
                    continue
                distance = min(abs(a - b) for a in listed[index] for b in sentences)
                if distance > WINDOW:
                    continue
                if in_markdown_block:
                    around_words = response_words
                else:
                    around_words = content_words(" ".join(record["sentences"][i] for i in listed[index]))
                relation, unsure = compare(
                    span, span_words, place_words, around_words, claim, claim_words[index], distance, weight
                )
                key = (record["response_id"], annotator, span_index, index)
                if key in review:
                    relation, unsure = ("carried" if review[key] else None), False
                elif unsure:
                    unsure_pairs.append({
                        "response_id": record["response_id"], "annotator": annotator, "span_index": span_index,
                        "claim_index": index, "type": span["type"], "span": span["text"],
                        "correction": span["correction"], "claim": claim, "rule": relation,
                    })
                    row["unsure"].append(index)
                    unsure_claims.add(index)
                    relation = "corrected" if relation == "corrected" else None
                if relation == "carried":
                    row["claims"].append(index)
                    carried_by[index][annotator].append(span_index)
                elif relation == "corrected":
                    row["corrected_in"].append(index)
                    corrects[index].add(annotator)
            row["status"] = "kept" if row["claims"] else "corrected" if row["corrected_in"] else "dropped"
            span_rows.append(row)

    claim_rows = []
    for index, claim in enumerate(claims):
        errors = [
            {"annotator": annotator, "span_index": span_index, "type": annotations[annotator]["spans"][span_index]["type"]}
            for annotator, spans in sorted(carried_by[index].items())
            for span_index in spans
        ]
        claim_rows.append({
            "response_id": record["response_id"], "generator": record["generator"],
            "claim_index": index, "claim": claim,
            "label": "false" if errors else "true",
            "annotators": sorted(annotations),
            "false_for": sorted(carried_by[index]),
            "error_types": sorted({error["type"] for error in errors}),
            "errors": errors,
            "states_correction": bool(corrects[index]),
            "unsure": index in unsure_claims,
        })
    return claim_rows, span_rows, unsure_pairs


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--show-unsure", action="store_true", help="print the unsettled pairs instead of a summary")
    args = parser.parse_args()

    annotations = collections.defaultdict(dict)
    for path in sorted(LABELS.glob("*.jsonl")):
        for row in map(json.loads, path.open(encoding="utf-8")):
            annotations[row["response_id"]][row["annotator"]] = row
    review = {}
    if REVIEW.exists():
        for row in map(json.loads, REVIEW.open(encoding="utf-8")):
            review[(row["response_id"], row["annotator"], row["span_index"], row["claim_index"])] = row["carried"]

    claim_rows, span_rows, unsure_pairs = [], [], []
    for record in map(json.loads, CLAIMS.open(encoding="utf-8")):
        if record["response_id"] in annotations:
            rows = align(record, annotations[record["response_id"]], review)
            claim_rows += rows[0]
            span_rows += rows[1]
            unsure_pairs += rows[2]

    if args.show_unsure:
        for pair in unsure_pairs:
            print(json.dumps(pair, ensure_ascii=False))
        return

    OUT.mkdir(parents=True, exist_ok=True)
    for name, rows in (("new_claims.jsonl", claim_rows), ("new_spans.jsonl", span_rows)):
        with (OUT / name).open("w", encoding="utf-8") as handle:
            for row in rows:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")

    responses = len({row["response_id"] for row in claim_rows})
    labels = collections.Counter(row["label"] for row in claim_rows)
    status = collections.Counter(row["status"] for row in span_rows)
    print(f"{responses} responses, {len(claim_rows)} claims: {labels['false']} false, {labels['true']} true")
    print(f"{len(span_rows)} spans: {status['kept']} kept, {status['corrected']} corrected, {status['dropped']} dropped")
    print(f"{len(unsure_pairs)} unsure pairs, {len(review)} reviewed -> {OUT}/")


if __name__ == "__main__":
    main()

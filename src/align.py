#!/usr/bin/env python3
"""Map extracted claims to the annotated error spans of their responses.

    python src/align.py                 # our responses: write results/alignment/new_*.jsonl
    python src/align.py --source fava   # the FAVA responses: write results/alignment/fava_*.jsonl
    python src/align.py --show-unsure   # print the pairs that the rules could not settle
    python src/align.py --without gemini   # our responses without annotation/labels/gemini.jsonl
    python src/align.py --extractor qwen3-8b   # the claims of another extractor (src/extract_mlx.py)

For our responses it reads annotation/labels/*.jsonl and
results/claims/veriscore/new.jsonl; for FAVA it reads
data/processed/fava_annotations.jsonl and results/claims/veriscore/fava.jsonl.
It writes two files for the responses that have labels:

    results/alignment/<source>_claims.jsonl   one line per claim: true or false, and why
    results/alignment/<source>_spans.jsonl    one line per error span: kept, corrected, or dropped

With --extractor NAME the claims come from results/claims/NAME/ and the files
are called <source>_NAME_claims.jsonl and <source>_NAME_spans.jsonl. A line of
review.jsonl belongs to VeriScore's extractor unless it has "extractor": NAME.

A claim "carries" a span when it states the marked error. A claim is false for
an annotator if it carries at least one of that annotator's spans, and `label`
is false if it is false for any annotator. A span is kept if some claim carries
it, corrected if no claim carries it but one states the annotator's correction
instead, and dropped otherwise.

The rules compare words, so they cannot read meaning. They settle a pair only
if the claim is listed under the span's own sentence or one of the two
sentences next to it:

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

A span that is a whole list item ("- **Yaqui**" under a heading) is treated a
little differently: a claim may name the other items of the list with it
("The family includes Yaqui, Pima, and Havasupai").

Some pairs are marked `unsure` and left for a reader to decide:

- a pair near the thresholds above;
- a pair that passes them, but whose claim is listed further away. A response
  can state an error twice, and VeriScore does not always list a claim under
  the sentence it comes from;
- a claim that uses a wrong or invented name, wherever it is listed;
- a claim that has the words of a short span and another word of its place,
  when the span has no claim at all (a verbose claim about one table row).

The last three kinds are raised only if the decision could change the span's
status or the claim's label. The claim labels are used only for our responses
with VeriScore's extractor, so everywhere else only the span's status counts.

A decision is recorded in results/alignment/review.jsonl, one line per pair:

    {"response_id": ..., "annotator": ..., "span_index": ..., "claim_index": ..., "carried": true, "by": ...}

A pair in which the claim states the correction instead has "carried": false
and "corrected": true. The file is read if it exists and overrides the rules.
Without an entry, an unsure pair counts as not carried. `by` names who decided:
"claude" read the pair; "codex+gemini" is the joint answer of the two judges of
scripts/check_alignment.py for a span in their sample. The file can also hold
a pair that the rules did not raise. A spot check found such pairs: a short
span that is a whole list item or a table cell, and a claim that has its words
but none of the other words of its line. For each extractor, every claim that
has all the words of a short span without a claim was then read. FAVA's
released text has lost its line breaks, so the rules cannot see that a span is
an item of a list. After the judges' second check, the 113 FAVA spans that
start a list item and that the rules called kept were read as well.

The decisions follow these conventions. A claim carries a span if it asserts
the same wrong detail about the same thing, or the marked statement or a part
of it; a part that the annotator's correction leaves unchanged does not count.
A claim that uses a wrong or invented name carries the span that marks the
name. For a `subjective` span the claim has to repeat the opinion. For a marked item
of a list, the item's place in the list is part of what is marked: a claim
that only says what the listed thing is (who a listed person is, where a
listed place lies, who made a listed work) does not carry it. If the item is
`invented`, any claim about it does.

Each FAVA annotation record counts as one annotator. FAVA spans whose
boundaries are damaged are left out (see load_fava).

Standard library only.
"""
import argparse
import collections
import difflib
import json
import math
import re
from pathlib import Path

LABELS = Path("annotation/labels")
FAVA = Path("data/processed/fava_annotations.jsonl")
CLAIMS = Path("results/claims/veriscore")
OUT = Path("results/alignment")
REVIEW = OUT / "review.jsonl"
TYPES = ("entity", "relation", "contradictory", "invented", "subjective", "unverifiable")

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
    """Equal, or two forms of one word ("bun", "buns"; "infidelity", "infidelitous"). Numbers must be equal."""
    if a == b:
        return True
    if a.isdigit() or b.isdigit():
        return False
    short, long = sorted((a, b), key=len)
    if len(short) >= 3 and long in (short + "s", short + "es"):
        return True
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


def indent(line):
    return len(line) - len(line.lstrip())


def is_item(line):
    return re.match(r"\s*([-*+]|\d+[.)])\s", line) is not None


def siblings(lines, index):
    """The other items of the list that lines[index] is an item of."""
    level, found_lines = indent(lines[index]), []
    for step in (-1, 1):
        position = index + step
        while 0 <= position < len(lines):
            line = lines[position]
            if line.strip():
                if indent(line) < level or not (is_item(line) or indent(line) > level):
                    break
                if indent(line) == level:
                    found_lines.append(line)
            position += step
    return found_lines


def parents(lines, index):
    """The lines above lines[index] that give it its subject: less indented items and the nearest heading."""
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


def has_detail(span_words, place_words, claim_words):
    """True if the claim has every word of a short span and another word of the span's place."""
    return 0 < len(span_words) <= SHORT and all(found(w, claim_words) for w in span_words) \
        and any(found(w, place_words) for w in claim_words if not found(w, span_words))


def share(part, whole, weight):
    """The weighted share of the words of `whole` that are found in `part`."""
    total = sum(weight(w) for w in whole)
    return sum(weight(w) for w in whole if found(w, part)) / total if total else 0.0


def uses_name(span, span_words, claim_words):
    """True if the span is a wrong or invented name and the claim uses that name."""
    return span["type"] in ("entity", "invented") and 0 < len(span_words) <= SHORT \
        and not any(w.isdigit() for w in span_words) and all(found(w, claim_words) for w in span_words)


def compare(span, span_words, place_words, around_words, claim, claim_words, distance, weight):
    """Return (relation, unsure): relation is "carried", "corrected", or None.

    `place_words` are the words of the span's place, and `around_words` those of
    the text around it.
    """
    other = [w for w in claim_words if not found(w, span_words)]
    here = sum(weight(w) for w in other if found(w, place_words))
    away = sum(weight(w) for w in other if not found(w, place_words) and found(w, around_words))
    same_place = 1.0 if away < ELSEWHERE else here / (here + away)

    if len(span_words) <= SHORT:
        if not span_words:
            # Only function words ("in", "after"): look for the exact phrase, and never be sure.
            phrase = " ".join(words(span["text"]))
            hit = f" {phrase} " in f" {' '.join(words(claim))} "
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

    claim_in_span = share(span_words, claim_words, weight)
    span_in_claim = share(claim_words, span_words, weight)
    if claim_in_span >= CLAIM_IN_SPAN or (span_in_claim >= SPAN_IN_CLAIM and same_place >= SAME_PLACE):
        return "carried", False
    unsure = distance == 0 and (claim_in_span >= UNSURE_CLAIM_IN_SPAN or span_in_claim >= UNSURE_SPAN_IN_CLAIM)
    return None, unsure


def align(record, annotations, review, labels_used=True):
    """Return (claim rows, span rows, unsure pairs) for one response.

    With `labels_used` false, a pair is raised as unsure only if it could change a span's status.
    """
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
    span_rows, unsure_pairs, elsewhere, same_subject = [], [], [], []

    def unsure_pair(row, index, rule, distance):
        unsure_pairs.append({
            "response_id": row["response_id"], "annotator": row["annotator"], "span_index": row["span_index"],
            "claim_index": index, "type": row["type"], "span": row["text"], "correction": row["correction"],
            "claim": claims[index], "rule": rule, "sentences_away": distance,
        })
        row["unsure"].append(index)
        unsure_claims.add(index)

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
            around_block = response_words
            if in_markdown_block and is_item(line) and set(content_words(line)) == set(span_words):
                # The span is a whole list item: a claim may name the other items of the list with it.
                around_block = response_words - set(content_words(" ".join(siblings(lines, line_index))))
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
                key = (record["response_id"], annotator, span_index, index)
                if key in review:
                    relation, unsure = review[key], False
                else:
                    if in_markdown_block:
                        around_words = around_block
                    else:
                        around_words = content_words(" ".join(record["sentences"][i] for i in listed[index]))
                    relation, unsure = compare(
                        span, span_words, place_words, around_words, claim, claim_words[index], distance, weight
                    )
                    if distance > WINDOW or (distance and not span_words):
                        # Listed further away, or a span of function words in another sentence:
                        # the rules can propose such a claim but not settle it.
                        if relation == "carried":
                            elsewhere.append((row, index, "carried", distance))
                        relation, unsure = None, False
                    if relation is None and not unsure and (not elsewhere or elsewhere[-1][:2] != (row, index)):
                        if uses_name(span, span_words, claim_words[index]):
                            elsewhere.append((row, index, None, distance))
                        elif has_detail(span_words, place_words, claim_words[index]):
                            same_subject.append((row, index, distance))
                if unsure:
                    unsure_pair(row, index, relation, distance)
                    relation = "corrected" if relation == "corrected" else None
                if relation == "carried":
                    row["claims"].append(index)
                    carried_by[index][annotator].append(span_index)
                elif relation == "corrected":
                    row["corrected_in"].append(index)
                    corrects[index].add(annotator)
            row["status"] = "kept" if row["claims"] else "corrected" if row["corrected_in"] else "dropped"
            span_rows.append(row)

    # A response can state an error twice, a wrong name can be used all through it, and a claim is
    # not always listed under the sentence it comes from. Such a pair is unsure if a decision
    # could change the span's status or the claim's label.
    for row, index, rule, distance in elsewhere:
        if not row["claims"] or (labels_used and not carried_by[index]):
            unsure_pair(row, index, rule, distance)
    # A claim that has the detail and another word of its place, but mostly words from elsewhere
    # (a verbose claim about one table row), is unsure if the span has no claim at all.
    for row, index, distance in same_subject:
        if not row["claims"]:
            unsure_pair(row, index, None, distance)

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


def load_new(without=()):
    """Our annotations as {response_id: {annotator: {"spans": [...]}}}, except the label files named in `without`."""
    annotations = collections.defaultdict(dict)
    for path in sorted(LABELS.glob("*.jsonl")):
        if path.stem in without:
            continue
        for row in map(json.loads, path.open(encoding="utf-8")):
            annotations[row["response_id"]][row["annotator"]] = row
    return annotations


def load_fava(responses):
    """FAVA's annotations in the same form, with offsets into `responses`; return them and a note.

    Some records of one response differ from the others by one space; their
    offsets are mapped onto the text the claims were extracted from.

    Four kinds of span are left out:
    - A span whose tag is not one of FAVA's six error types. Annotators made
      up such tags for comments ("missing info", "wrong publisher").
    - A span with a boundary inside a word or a number. In the released data
      many spans are shifted by a few characters ("8) -" for "2018"), and the
      intended text cannot be recovered reliably. A boundary between a letter
      and a digit, or between a lower-case and an upper-case letter, counts as
      intact: the released text has lost line breaks at such places.
    - A span without a letter or digit. These mark missing punctuation or
      missing information, which no claim can state.
    - An `entity` span without a content word, which cannot be a name, number,
      date, or place.
    """
    def kind(character):
        return "digit" if character.isdigit() else "upper" if character.isupper() else \
            "lower" if character.isalpha() else None

    def inside_word(text, index):
        if not 0 < index < len(text):
            return False
        before, after = kind(text[index - 1]), kind(text[index])
        if before is None or after is None or (before == "digit") != (after == "digit"):
            return False
        return (before, after) != ("lower", "upper")

    annotations = collections.defaultdict(dict)
    left_out = collections.Counter()
    for row in map(json.loads, FAVA.open(encoding="utf-8")):
        text = responses[row["response_id"]]
        blocks = None
        if row["response"] != text:
            blocks = difflib.SequenceMatcher(None, row["response"], text, autojunk=False).get_opcodes()

        def onto_text(offset):
            for tag, i1, i2, j1, j2 in blocks:
                if offset <= i2:
                    return j1 + offset - i1 if tag == "equal" else j1
            return len(text)

        spans = []
        for span in row["spans"]:
            start, end = (span["start"], span["end"]) if blocks is None else map(onto_text, (span["start"], span["end"]))
            if span["type"] not in TYPES:
                left_out["with a tag outside the six types"] += 1
            elif inside_word(text, start) or inside_word(text, end):
                left_out["with a boundary inside a word"] += 1
            elif not any(character.isalnum() for character in text[start:end]):
                left_out["without a letter or digit"] += 1
            elif span["type"] == "entity" and not content_words(text[start:end]):
                left_out["entity spans without a content word"] += 1
            else:
                spans.append({"type": span["type"], "start": start, "end": end,
                              "text": text[start:end], "correction": span["correction"]})
        annotations[row["response_id"]][row["annotation_id"]] = {"spans": spans}
    note = "FAVA spans left out: " + ", ".join(f"{count} {reason}" for reason, count in left_out.items())
    return annotations, note


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--source", default="new", choices=("new", "fava"))
    parser.add_argument("--show-unsure", action="store_true", help="print the unsettled pairs instead of a summary")
    parser.add_argument("--without", nargs="+", default=[], metavar="NAME",
                        help="our responses only: leave out annotation/labels/NAME.jsonl")
    parser.add_argument("--extractor", default=CLAIMS.name, metavar="NAME",
                        help="align the claims in results/claims/NAME/ (default: VeriScore's extractor)")
    args = parser.parse_args()

    name = args.source if args.extractor == CLAIMS.name else f"{args.source}_{args.extractor}"
    records = [json.loads(line) for line in (CLAIMS.parent / args.extractor / f"{args.source}.jsonl").open(encoding="utf-8")]
    if args.source == "new":
        annotations, note = load_new(args.without), None
    else:
        annotations, note = load_fava({record["response_id"]: record["response"] for record in records})
    review = {}
    if REVIEW.exists():
        for row in map(json.loads, REVIEW.open(encoding="utf-8")):
            if row.get("extractor", CLAIMS.name) != args.extractor:
                continue
            key = (row["response_id"], row["annotator"], row["span_index"], row["claim_index"])
            review[key] = "carried" if row["carried"] else "corrected" if row.get("corrected") else None

    claim_rows, span_rows, unsure_pairs = [], [], []
    for record in records:
        if record["response_id"] in annotations:
            rows = align(record, annotations[record["response_id"]], review,
                         labels_used=args.source == "new" and args.extractor == CLAIMS.name)
            claim_rows += rows[0]
            span_rows += rows[1]
            unsure_pairs += rows[2]

    if args.show_unsure:
        for pair in unsure_pairs:
            print(json.dumps(pair, ensure_ascii=False))
        return

    OUT.mkdir(parents=True, exist_ok=True)
    for kind, rows in (("claims", claim_rows), ("spans", span_rows)):
        with (OUT / f"{name}_{kind}.jsonl").open("w", encoding="utf-8") as handle:
            for row in rows:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")

    responses = len({row["response_id"] for row in claim_rows})
    labels = collections.Counter(row["label"] for row in claim_rows)
    status = collections.Counter(row["status"] for row in span_rows)
    print(f"{responses} responses, {len(claim_rows)} claims: {labels['false']} false, {labels['true']} true")
    print(f"{len(span_rows)} spans: {status['kept']} kept, {status['corrected']} corrected, {status['dropped']} dropped")
    print(f"{len(unsure_pairs)} unsure pairs, {len(review)} reviewed -> {OUT}/")
    if note:
        print(note)


if __name__ == "__main__":
    main()

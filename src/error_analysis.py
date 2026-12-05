#!/usr/bin/env python3
"""Where the marked errors of our responses are lost, as Markdown tables.

    python src/error_analysis.py > results/tables/error_analysis.md

The tables of E1, E2, and E3 say how many errors each stage loses. This script
looks at which ones.

Extraction, for the three extractors of src/extractor_table.py:

1. Dropped errors by the shape of the sentence that the error stands in.
   VeriScore splits a response with spaCy, which often returns a Markdown
   block (a heading with its list items, the rows of a table) as one sentence
   of several lines. All three extractors were given the same sentences.
2. Dropped errors by the layout of the line that the error stands in.
3. What each extractor wrote for sentences of each shape.

Verification, for the claims of VeriScore's extractor and the five verifiers of
src/pipeline_table.py:

4. By how many verifiers a false claim is called true.
5. Whether the verifiers miss the same false claims.
6. Miss rate by the length of the marked error.
7. Miss rate by whether the search results repeat the wrong detail. The search
   query is the claim itself, so the results can repeat what the claim says.
   Looked at for the false claims that state a short `entity` error (at most
   three content words). The detail is "in the results" if each of its content
   words stands in a title or a snippet.

Both stages:

8. By how many verifiers each marked error is caught.

Every interval is a 95% percentile bootstrap interval over prompts; a prompt
has one response of each generator.

Standard library only.
"""
import argparse
import collections
import json
import random
from pathlib import Path

from align import SHORT, content_words, found, is_item, sentence_bounds

CLAIMS = Path("results/claims")
ALIGNMENT = Path("results/alignment")
VERDICTS = Path("results/verdicts")
EVIDENCE = Path("results/evidence/serper.jsonl")
MODELS = ("llama-3.1-8b-instruct", "qwen3-8b")
EXTRACTORS = ("veriscore",) + MODELS
SHORT_NAME = {"veriscore": "VeriScore", "llama-3.1-8b-instruct": "Llama", "qwen3-8b": "Qwen"}
# name, file, the verdict that means "true", whether the verifier reads the search results
VERIFIERS = (
    ("Llama, no evidence", "noevidence/llama-3.1-8b-instruct.jsonl", "true", False),
    ("Qwen, no evidence", "noevidence/qwen3-8b.jsonl", "true", False),
    ("Llama, evidence", "evidence/llama-3.1-8b-instruct.jsonl", "true", True),
    ("Qwen, evidence", "evidence/qwen3-8b.jsonl", "true", True),
    ("VeriScore verifier, evidence", "veriscore/llama3-claim-verifier.jsonl", "supported", True),
)
SHAPES = ("1 line", "2 or 3 lines", "4 or more lines")
LAYOUTS = ("paragraph", "list item", "table row", "heading")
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


def share(rows, field):
    return sum(bool(item[field]) for item in rows) / len(rows) if rows else None


def shape(sentence):
    lines = sum(1 for line in sentence.split("\n") if line.strip())
    return SHAPES[0] if lines <= 1 else SHAPES[1] if lines <= 3 else SHAPES[2]


def layout(response, start):
    """The kind of line that the character at `start` stands in."""
    begin = response.rfind("\n", 0, start) + 1
    end = response.find("\n", start)
    line = response[begin:len(response) if end < 0 else end]
    if line.lstrip().startswith("|"):
        return "table row"
    if line.lstrip().startswith("#"):
        return "heading"
    return "list item" if is_item(line) else "paragraph"


def in_results(text, bag):
    """True if every content word of `text` stands in the titles and snippets."""
    return all(found(word, bag) for word in content_words(text))


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--resamples", type=int, default=10000)
    args = parser.parse_args()
    rng = random.Random(SEED)

    records = {extractor: {record["response_id"]: record for record in read_jsonl(CLAIMS / extractor / "new.jsonl")}
               for extractor in EXTRACTORS}
    # One row per marked span: whether each extractor dropped it, and where it stands.
    spans = {}
    for extractor in EXTRACTORS:
        name = "new" if extractor == "veriscore" else f"new_{extractor}"
        for span in read_jsonl(ALIGNMENT / f"{name}_spans.jsonl"):
            key = (span["response_id"], span["annotator"], span["span_index"])
            entry = spans.setdefault(key, dict(span))
            entry[extractor] = span["status"] != "kept"
    for span in spans.values():
        record = records["veriscore"][span["response_id"]]
        bounds = sentence_bounds(record["response"], record["sentences"])
        over = [index for index, (start, end) in enumerate(bounds) if start < span["end"] and span["start"] < end]
        longest = max(over, key=lambda index: len(record["sentences"][index]))
        span["shape"] = shape(record["sentences"][longest])
        span["layout"] = layout(record["response"], span["start"])
        span["no_claim"] = all(not record["claims"][index] for index in over)
        span["detail"] = len(content_words(span["text"])) <= SHORT
    by_key = spans
    spans = list(spans.values())

    called_true = {}
    for name, file, true_word, _ in VERIFIERS:
        called_true[name] = {(verdict["response_id"], verdict["claim_index"]): verdict["verdict"] == true_word
                             for verdict in read_jsonl(VERDICTS / file)}
    names = [name for name, _, _, _ in VERIFIERS]
    with_evidence = [name for name, _, _, evidence in VERIFIERS if evidence]
    claims = read_jsonl(ALIGNMENT / "new_claims.jsonl")
    for claim in claims:
        key = (claim["response_id"], claim["claim_index"])
        for name in names:
            claim[name] = called_true[name][key]
    false_claims = [claim for claim in claims if claim["label"] == "false"]

    prompts = sorted({prompt_of(span["response_id"]) for span in spans})
    samples = [rng.choices(prompts, k=len(prompts)) for _ in range(args.resamples)]

    def resampled(rows, statistic):
        by_prompt = collections.defaultdict(list)
        for item in rows:
            by_prompt[prompt_of(item["response_id"])].append(item)
        return [statistic([item for prompt in sample for item in by_prompt[prompt]]) for sample in samples]

    def with_interval(rows, field, signed=False):
        if not rows:
            return "n/a"
        return f"{percent(share(rows, field), signed)} {interval(resampled(rows, lambda sample: share(sample, field)), signed)}"

    print("# Error analysis: which errors are lost")
    print(f"\n{len(spans)} marked error spans and {len(claims)} claims of VeriScore's extractor, {len(false_claims)} of them "
          f"false, in {len(records['veriscore'])} responses to {len(prompts)} prompts. Shares are in percent. "
          f"{args.resamples} bootstrap resamples of the prompts, seed {SEED}.")

    print("\n## 1. Extraction: dropped errors by the shape of the sentence\n")
    print("A sentence is what spaCy returned to the extractor. A Markdown block often comes back as one sentence "
          "of several lines.\n")
    row("The error stands in a sentence of", "Error spans", *[f"Dropped, {SHORT_NAME[e]}" for e in EXTRACTORS])
    row("---", *["---:"] * (1 + len(EXTRACTORS)))
    for name in SHAPES:
        rows = [span for span in spans if span["shape"] == name]
        row(name, len(rows), *[with_interval(rows, extractor) for extractor in EXTRACTORS])
    row("all", len(spans), *[with_interval(spans, extractor) for extractor in EXTRACTORS])

    dropped = [span for span in spans if span["veriscore"]]
    print(f"\nOf the {len(dropped)} spans that VeriScore's extractor drops:\n")
    row("The error stands in a sentence of", "Dropped spans", "Share of the dropped spans", "Of these, in a sentence without any claim")
    row("---", *["---:"] * 3)
    for name in SHAPES:
        rows = [span for span in dropped if span["shape"] == name]
        row(name, len(rows), percent(len(rows) / len(dropped)), sum(span["no_claim"] for span in rows))
    row("all", len(dropped), "100.0", sum(span["no_claim"] for span in dropped))

    print("\n## 2. Extraction: dropped errors by the layout of the line\n")
    row("The error stands in a", "Error spans", *[f"Dropped, {SHORT_NAME[e]}" for e in EXTRACTORS])
    row("---", *["---:"] * (1 + len(EXTRACTORS)))
    for name in LAYOUTS:
        rows = [span for span in spans if span["layout"] == name]
        row(name, len(rows), *[with_interval(rows, extractor) for extractor in EXTRACTORS])
    print("\nBy the generator of the response, VeriScore's extractor:\n")
    row("Responses of", "Error spans", "In a sentence of one line", "Dropped there", "In a sentence of several lines", "Dropped there")
    row("---", *["---:"] * 5)
    for generator in MODELS:
        rows = [span for span in spans if span["generator"] == generator]
        one = [span for span in rows if span["shape"] == SHAPES[0]]
        several = [span for span in rows if span["shape"] != SHAPES[0]]
        row(SHORT_NAME[generator], len(rows), percent(len(one) / len(rows)), percent(share(one, "veriscore")),
            percent(len(several) / len(rows)), percent(share(several, "veriscore")))

    print("\n## 3. Extraction: what each extractor wrote, by the shape of the sentence\n")
    row("Extractor", "Sentence of", "Sentences", "Words", "Without a claim", "Claims", "Claims per 100 words")
    row("---", "---", *["---:"] * 5)
    for extractor in EXTRACTORS:
        totals = collections.defaultdict(lambda: collections.Counter())
        for record in records[extractor].values():
            for sentence, sentence_claims in zip(record["sentences"], record["claims"]):
                total = totals[shape(sentence)]
                total["sentences"] += 1
                total["words"] += len(sentence.split())
                total["claims"] += len(sentence_claims)
                total["empty"] += not sentence_claims
        for name in SHAPES:
            total = totals[name]
            row(SHORT_NAME[extractor], name, total["sentences"], total["words"],
                percent(total["empty"] / total["sentences"]), total["claims"], f"{100 * total['claims'] / total['words']:.1f}")

    print("\n## 4. Verification: by how many verifiers a false claim is called true\n")
    row("Verifiers", *[f"By {count}" for count in range(len(names) + 1)])
    row("---", *["---:"] * (len(names) + 1))
    for label, group in (("All five", names), ("The three with evidence", with_evidence),
                         ("The two generators, no evidence", names[:2]), ("The two generators, evidence", names[2:4])):
        counts = collections.Counter(sum(claim[name] for name in group) for claim in false_claims)
        row(label, *[percent(counts[count] / len(false_claims)) if count <= len(group) else ""
                     for count in range(len(names) + 1)])

    print("\n## 5. Verification: do the verifiers miss the same false claims\n")
    print("Of the false claims that the verifier of the row calls true, the share that the verifier of the column "
          "also calls true.\n")
    row("", "Misses", *names)
    row("---", *["---:"] * (1 + len(names)))
    for first in names:
        missed = [claim for claim in false_claims if claim[first]]
        row(first, len(missed), *["" if second == first else percent(share(missed, second)) for second in names])

    print("\n## 6. Verification: miss rate by the length of the marked error\n")
    print(f"A detail is a span of at most {SHORT} content words. A claim can state errors of both kinds.\n")
    for claim in false_claims:
        kinds = {by_key[claim["response_id"], error["annotator"], error["span_index"]]["detail"] for error in claim["errors"]}
        claim["kind"] = "details only" if kinds == {True} else "statements only" if kinds == {False} else "both"
    row("The claim states", "False claims", *names)
    row("---", *["---:"] * (1 + len(names)))
    for kind in ("details only", "statements only", "both"):
        rows = [claim for claim in false_claims if claim["kind"] == kind]
        row(kind, len(rows), *[with_interval(rows, name) for name in names])

    print("\n## 7. Verification: miss rate by whether the search results repeat the wrong detail\n")
    evidence = {item["query"]: item["results"] for item in read_jsonl(EVIDENCE)}
    looked_at = []
    for claim in false_claims:
        details = [by_key[claim["response_id"], error["annotator"], error["span_index"]] for error in claim["errors"]]
        details = [span for span in details if span["type"] == "entity" and span["detail"] and content_words(span["text"])]
        if not details:
            continue
        bag = set(content_words(" ".join(item["title"] + " " + item["snippet"] for item in evidence[claim["claim"].strip()])))
        claim["repeated"] = any(in_results(span["text"], bag) for span in details)
        looked_at.append(claim)
    print(f"{len(looked_at)} false claims state a short `entity` error. The verifiers without evidence do not read the "
          "search results; their rows show how hard the two groups of claims are without them.\n")
    groups = (("repeat the wrong detail", [claim for claim in looked_at if claim["repeated"]]),
              ("do not repeat it", [claim for claim in looked_at if not claim["repeated"]]))
    row("Verifier", *[f"Miss rate, results {label} ({len(rows)} claims)" for label, rows in groups], "Difference", "95% interval")
    row("---", *["---:"] * 4)

    def gap(field):
        def statistic(sample):
            first = share([claim for claim in sample if claim["repeated"]], field)
            second = share([claim for claim in sample if not claim["repeated"]], field)
            return None if None in (first, second) else first - second
        return statistic
    for name in names:
        row(name, *[percent(share(rows, name)) for _, rows in groups], percent(gap(name)(looked_at), signed=True),
            interval(resampled(looked_at, gap(name)), signed=True))
    print("\nChange in the miss rate from no evidence to evidence, for the same verifier:\n")
    row("Verifier", *[f"Results {label}" for label, _ in groups], "Difference", "95% interval")
    row("---", *["---:"] * 4)
    for model in MODELS:
        before, after = f"{SHORT_NAME[model]}, no evidence", f"{SHORT_NAME[model]}, evidence"

        def change(sample, before=before, after=after):
            return share(sample, after) - share(sample, before) if sample else None

        def change_gap(sample):
            first = change([claim for claim in sample if claim["repeated"]])
            second = change([claim for claim in sample if not claim["repeated"]])
            return None if None in (first, second) else first - second
        row(SHORT_NAME[model], *[f"{percent(change(rows), signed=True)} {interval(resampled(rows, change), signed=True)}"
                                 for _, rows in groups],
            percent(change_gap(looked_at), signed=True), interval(resampled(looked_at, change_gap), signed=True))

    print("\n## 8. Both stages: by how many verifiers a marked error is caught\n")
    print("A marked error is caught by a verifier if the verifier calls at least one of the claims that state it false.\n")
    for span in spans:
        keys = [(span["response_id"], index) for index in span["claims"]]
        span["caught_by"] = [name for name in names if any(not called_true[name][key] for key in keys)]
        span["lost"] = not keys
        span["none"] = bool(keys) and not span["caught_by"]
        span["some"] = bool(keys) and 0 < len(span["caught_by"]) < len(names)
        span["every"] = len(span["caught_by"]) == len(names)
        span["any_evidence"] = any(name in span["caught_by"] for name in with_evidence)
        span["any"] = bool(span["caught_by"])
    row("Responses of", "Error spans", "Lost in extraction", "Stated in a claim, caught by no verifier",
        "Caught by one to four", "Caught by all five", "Caught by at least one", "Caught by at least one with evidence")
    row("---", *["---:"] * 7)
    for generator in (None,) + MODELS:
        rows = [span for span in spans if generator in (None, span["generator"])]
        row("both" if generator is None else SHORT_NAME[generator], len(rows),
            *[percent(share(rows, field)) for field in ("lost", "none", "some", "every")],
            with_interval(rows, "any"), with_interval(rows, "any_evidence"))


if __name__ == "__main__":
    main()

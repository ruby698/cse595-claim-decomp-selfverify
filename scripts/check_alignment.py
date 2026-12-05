#!/usr/bin/env python3
"""Check the claim-to-span alignment with independent judges.

    python scripts/check_alignment.py score              # the first round
    python scripts/check_alignment.py score --round 2

    # draw a new round, on spans that the earlier rounds did not use
    python scripts/check_alignment.py sample --out ../alignment_check_3 --round 3

`sample` draws error spans from results/alignment/<source>_spans.jsonl: for
each source, --kept spans that the alignment calls kept and --dropped spans
that it calls dropped. It writes

    <out>/items.jsonl                                   what a judge reads; it holds no alignment results
    results/alignment/checks/round<n>/key.jsonl         the alignment's answer for each item

An item is one response with one marked error, and the numbered claims of that
response. A judge lists the claims that state the marked error, in
answers_<name>.jsonl, one line per item: {"id": ..., "claims": [3, 7]}.

The judges of the two rounds so far, Codex and Gemini, were given a folder with
items.jsonl and INSTRUCTIONS.md and nothing else. Those two files and the
judges' answers were stored next to the key afterwards, in
results/alignment/checks/round<n>/.

`score` compares each answers file with the alignment and with the other
judges. It prints how often they agree on kept or dropped and on single
claims, and the items on which a judge and the alignment disagree. The key
holds the alignment as it was when the sample was drawn, so this part keeps
describing that version: after the first round, the judges' joint answers were
written into results/alignment/review.jsonl. The last part uses the labels as
they are now: of the claims that every judge lists for a sampled span, the
share that results/alignment/<source>_claims.jsonl calls false.

Standard library only.
"""
import argparse
import collections
import itertools
import json
import random
from pathlib import Path

ALIGNMENT = Path("results/alignment")
CLAIMS = Path("results/claims/veriscore")
SOURCES = ("fava", "new")
SEED = 595


def read_jsonl(path):
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def write_jsonl(path, rows):
    with open(path, "w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def round_dir(round_number):
    return ALIGNMENT / "checks" / f"round{round_number}"


def key_path(round_number):
    return round_dir(round_number) / "key.jsonl"


def sample(args):
    rng = random.Random(SEED + args.round - 1)
    used = {(row["response_id"], row["annotator"], row["span_index"])
            for earlier in range(1, args.round) for row in read_jsonl(key_path(earlier))}
    items, key = [], []
    for source in SOURCES:
        records = {record["response_id"]: record for record in read_jsonl(CLAIMS / f"{source}.jsonl")}
        spans = read_jsonl(ALIGNMENT / f"{source}_spans.jsonl")
        chosen = []
        for status, wanted in (("kept", args.kept), ("dropped", args.dropped)):
            pool = [span for span in spans if span["status"] == status
                    and (span["response_id"], span["annotator"], span["span_index"]) not in used]
            chosen += rng.sample(pool, min(wanted, len(pool)))
        rng.shuffle(chosen)
        for number, span in enumerate(chosen, 1):
            record = records[span["response_id"]]
            text = record["response"]
            item_id = f"{source}-{number:03d}"
            items.append({
                "id": item_id,
                "error_type": span["type"],
                "correction": span["correction"],
                "response": text[:span["start"]] + "[[" + text[span["start"]:span["end"]] + "]]" + text[span["end"]:],
                "claims": [f"{index}. {claim}" for index, claim in enumerate(record["all_claims"], 1)],
            })
            key.append({
                "id": item_id, "source": source, "response_id": span["response_id"],
                "annotator": span["annotator"], "span_index": span["span_index"],
                "status": span["status"], "claims": [index + 1 for index in span["claims"]],
            })
    args.out.mkdir(parents=True, exist_ok=True)
    key_path(args.round).parent.mkdir(parents=True, exist_ok=True)
    write_jsonl(args.out / "items.jsonl", items)
    write_jsonl(key_path(args.round), key)
    print(f"{len(items)} items -> {args.out / 'items.jsonl'}; key -> {key_path(args.round)}")


def score(args):
    args.dir = args.dir or round_dir(args.round)
    key = {row["id"]: row for row in read_jsonl(key_path(args.round))}
    sizes = {row["id"]: len(row["claims"]) for row in read_jsonl(args.dir / "items.jsonl")}
    judges = {"alignment": {item: set(row["claims"]) for item, row in key.items()}}
    for path in sorted(args.dir.glob("answers_*.jsonl")):
        answers = {row["id"]: set(row["claims"]) for row in read_jsonl(path)}
        unknown = sorted(set(answers) - set(key))
        missing = len(set(key) - set(answers))
        if unknown or missing:
            print(f"{path.name}: {missing} items without an answer, {len(unknown)} unknown ids {unknown[:5]}")
        judges[path.stem[len("answers_"):]] = answers
    if len(judges) == 1:
        raise SystemExit(f"no answers_<name>.jsonl in {args.dir}")

    print("Agreement on kept or dropped, and on single claims (a claim counts if either side lists it)")
    for first, second in itertools.combinations(judges, 2):
        shared = sorted(set(judges[first]) & set(judges[second]))
        same = collections.Counter()
        both = either = 0
        for item in shared:
            a, b = judges[first][item], judges[second][item]
            same[key[item]["source"], key[item]["status"]] += bool(a) == bool(b)
            both += len(a & b)
            either += len(a | b)
        totals = collections.Counter((key[item]["source"], key[item]["status"]) for item in shared)
        cells = ", ".join(f"{source} {status} {same[source, status]}/{totals[source, status]}"
                          for source, status in sorted(totals))
        print(f"  {first} vs {second}: {sum(same.values())}/{len(shared)} items ({cells}); "
              f"claims {both}/{either}")

    print("\nItems where a judge and the alignment disagree on kept or dropped")
    for item, row in key.items():
        differing = [name for name, answers in judges.items()
                     if name != "alignment" and item in answers and bool(answers[item]) != bool(row["claims"])]
        if differing:
            listed = "; ".join(f"{name}: {sorted(judges[name][item])}" for name in differing)
            print(f"  {item} ({sizes[item]} claims) alignment: {row['status']} {row['claims']}; {listed}")

    print("\nThe labels now: of the claims that every judge lists for a sampled span, those labelled false")
    names = [name for name in judges if name != "alignment"]
    for source in SOURCES:
        labels = {(row["response_id"], row["claim_index"]): row["label"]
                  for row in read_jsonl(ALIGNMENT / f"{source}_claims.jsonl")}
        listed = [(row["response_id"], claim - 1) for item, row in key.items() if row["source"] == source
                  for claim in set.intersection(*[judges[name].get(item, set()) for name in names])]
        false = sum(labels[pair] == "false" for pair in listed)
        print(f"  {source}: {false}/{len(listed)} claims")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    sampler = commands.add_parser("sample")
    sampler.add_argument("--out", type=Path, required=True)
    sampler.add_argument("--kept", type=int, default=40, help="kept spans per source")
    sampler.add_argument("--dropped", type=int, default=30, help="dropped spans per source")
    sampler.set_defaults(run=sample)
    scorer = commands.add_parser("score")
    scorer.add_argument("--dir", type=Path, help="folder with items.jsonl and the answers; default: the round's folder")
    scorer.set_defaults(run=score)
    for command in (sampler, scorer):
        command.add_argument("--round", type=int, default=1)
    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()

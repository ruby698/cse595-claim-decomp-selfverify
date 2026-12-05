#!/usr/bin/env python3
"""Create and check the files in which we mark errors in the generated responses.

    python scripts/annotate.py check                    # validate every file, export finished ones, show progress
    python scripts/annotate.py check --annotator xinqi  # only one annotator's folder
    python scripts/annotate.py plan                     # who annotates which prompts
    python scripts/annotate.py make                     # create the annotation files (already done)

Layout (the guidelines are in annotation/README.md):

    annotation/sample.jsonl             the usable prompts in a fixed random order
    annotation/<name>/calibration/      ranks 1-3, the same six files for every annotator
    annotation/<name>/main/             that annotator's share of ranks 4-35
    annotation/labels/<name>.jsonl      written by `check` from the finished files
    annotation/gemini/main/             a second annotation of victor's main-round files, made with Gemini;
                                        `check` validates and exports it like an annotator's folder

`make` never overwrites a file that exists. A file is finished once its MINUTES
line is filled. `check` accepts a file whose editor removed spaces at line ends
or changed the line endings; any other change to the response text is an error.
The exported span offsets always refer to the unchanged response text.

annotation/sample.jsonl was written once by `python scripts/annotate.py sample`.
It holds the usable prompts in random order, so the first N ranks are a random
sample for any N, and it hides which model wrote a response (slots a and b are
assigned at random). Do not redraw it.

Standard library only.
"""
import argparse
import collections
import json
import random
import re
import sys
from pathlib import Path

RESPONSES = Path("results/responses")  # the raw model output is the text we annotate
ROOT = Path("annotation")
SAMPLE = ROOT / "sample.jsonl"
LABELS = ROOT / "labels"

ANNOTATORS = ("cheng", "xinqi", "victor")
SECOND_ANNOTATIONS = ("gemini",)  # checked and exported, but not part of the plan
CALIBRATION_RANKS = (1, 2, 3)  # every annotator gets these
LAST_RANK = 35                 # claims are extracted for ranks 1-35
SECOND_EVERY = 5               # every fifth prompt of the main round gets a second annotator

TYPES = ("entity", "relation", "contradictory", "invented", "subjective", "unverifiable")
ELEMENT = re.compile(r"<(%s)><delete>(.*?)</delete>(?:<mark>(.*?)</mark>)?</\1>" % "|".join(TYPES), re.S)
ANY_TAG = re.compile(r"</?[a-z_]+>")
LINE_END_SPACES = re.compile(r"[ \t]+(?=\n|\Z)")
SEPARATOR = "=" * 10
SEED = 595
MIN_WORDS = 50  # a prompt is usable if both responses ended on their own and have at least this many words


def load_responses():
    return {
        record["response_id"]: record
        for path in sorted(RESPONSES.glob("*.jsonl"))
        for record in map(json.loads, path.open(encoding="utf-8"))
    }


def load_sample():
    return {row["rank"]: row for row in map(json.loads, SAMPLE.open(encoding="utf-8"))}


def prompt_words(responses, sample, rank):
    return sum(len(responses[sample[rank][slot]]["response"].split()) for slot in "ab")


def assignments(responses, sample, last=LAST_RANK):
    """Return {annotator: {"calibration": [ranks], "main": [ranks]}}.

    The calibration prompts go to everyone. Each later prompt goes to the
    annotator with the fewest words so far; every fifth one also goes to a
    second annotator, chosen the same way. Ranks are handled in order, so a
    different `last` leaves the shares of the earlier ranks unchanged.
    """
    plan = {name: {"calibration": list(CALIBRATION_RANKS), "main": []} for name in ANNOTATORS}
    load = dict.fromkeys(ANNOTATORS, 0)
    for count, rank in enumerate(range(CALIBRATION_RANKS[-1] + 1, last + 1), 1):
        people = 2 if count % SECOND_EVERY == 0 else 1
        for name in sorted(ANNOTATORS, key=lambda n: (load[n], ANNOTATORS.index(n)))[:people]:
            plan[name]["main"].append(rank)
            load[name] += prompt_words(responses, sample, rank)
    return plan


def parse_annotated(body):
    """Return (text without tags, spans); span offsets index into the text."""
    pieces, spans, pos, length = [], [], 0, 0
    for match in ELEMENT.finditer(body):
        before, wrong = body[pos:match.start()], match.group(2)
        length += len(before)
        if not wrong.strip():
            raise ValueError(f"empty <delete> after: ...{before[-40:]!r}")
        spans.append({
            "type": match.group(1),
            "start": length,
            "end": length + len(wrong),
            "text": wrong,
            "correction": (match.group(3) or "").strip() or None,
        })
        length += len(wrong)
        pieces += [before, wrong]
        pos = match.end()
    pieces.append(body[pos:])
    text = "".join(pieces)
    stray = ANY_TAG.search(text)
    if stray:
        near = text[max(0, stray.start() - 40):stray.end() + 40]
        raise ValueError(
            f"{stray.group(0)} is not part of a complete "
            f"<type><delete>...</delete><mark>...</mark></type>, near: {near!r}"
        )
    return text, spans


def without_line_end_spaces(text):
    """Return `text` as an editor that trims line ends would save it, and for
    each character of the result its index in `text`."""
    kept, pos = [], 0
    for match in LINE_END_SPACES.finditer(text):
        kept.extend(range(pos, match.start()))
        pos = match.end()
    kept.extend(range(pos, len(text)))
    while kept and text[kept[-1]] == "\n":
        kept.pop()
    return "".join(text[index] for index in kept), kept


def spans_in_original(text, spans, original):
    """Check that `text` is the original response, and move the spans onto it.

    `text` may differ from `original` in spaces at line ends. Spans lose
    surrounding whitespace, and their offsets and text refer to `original`.
    """
    saved, saved_index = without_line_end_spaces(text)
    wanted, wanted_index = without_line_end_spaces(original)
    if saved != wanted:
        at = next((i for i, (x, y) in enumerate(zip(saved, wanted)) if x != y), min(len(saved), len(wanted)))
        raise ValueError(
            f"the text was changed: original {wanted[max(0, at - 30):at + 30]!r}, "
            f"file {saved[max(0, at - 30):at + 30]!r}"
        )
    position = {index: n for n, index in enumerate(saved_index)}
    moved = []
    for span in spans:
        start, end = span["start"], span["end"]
        while text[start].isspace():
            start += 1
        while text[end - 1].isspace():
            end -= 1
        first, last = wanted_index[position[start]], wanted_index[position[end - 1]]
        moved.append({**span, "start": first, "end": last + 1, "text": original[first:last + 1]})
    return moved


def cuts_word(text, index):
    """True if `index` falls between two ASCII letters or digits."""
    return 0 < index < len(text) and all(c.isascii() and c.isalnum() for c in text[index - 1:index + 1])


def read_annotation_file(path):
    """Return (header dict, annotated body)."""
    content = path.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    head, found, body = content.partition(f"\n{SEPARATOR}\n")
    if not found:
        raise ValueError(f"the line {SEPARATOR} is missing")
    header = {}
    for line in head.split("\n"):
        key, _, value = line.partition(":")
        header[key.strip()] = value.strip()
    return header, body


def cmd_sample(args):
    if SAMPLE.exists():
        sys.exit(f"{SAMPLE} exists. It must not change once annotation has started; delete it to redraw.")
    pairs = collections.defaultdict(list)
    for record in load_responses().values():
        pairs[record["prompt_id"]].append(record)
    usable = sorted(
        prompt_id for prompt_id, pair in pairs.items()
        if len(pair) == 2 and all(
            r["finish_reason"] == "stop" and len(r["response"].split()) >= MIN_WORDS for r in pair
        )
    )
    rng = random.Random(SEED)
    rng.shuffle(usable)
    SAMPLE.parent.mkdir(parents=True, exist_ok=True)
    with SAMPLE.open("w", encoding="utf-8") as handle:
        for rank, prompt_id in enumerate(usable, 1):
            ids = sorted(r["response_id"] for r in pairs[prompt_id])
            rng.shuffle(ids)
            first = pairs[prompt_id][0]
            handle.write(json.dumps({
                "rank": rank, "prompt_id": prompt_id, "dataset": first["dataset"],
                "prompt": first["prompt"], "a": ids[0], "b": ids[1],
            }, ensure_ascii=False) + "\n")
    print(f"{len(usable)} usable prompts of {len(pairs)} -> {SAMPLE}")


def cmd_plan(args):
    responses, sample = load_responses(), load_sample()
    for name, rounds in assignments(responses, sample, args.last).items():
        for round_name, ranks in rounds.items():
            words = sum(prompt_words(responses, sample, rank) for rank in ranks)
            print(f"{name:8s} {round_name:12s} {2 * len(ranks):3d} files {words:6d} words  "
                  f"ranks {','.join(map(str, ranks))}")


def cmd_make(args):
    responses, sample = load_responses(), load_sample()
    for name, rounds in assignments(responses, sample, args.last).items():
        for round_name, ranks in rounds.items():
            folder = ROOT / name / round_name
            folder.mkdir(parents=True, exist_ok=True)
            written = 0
            for rank in ranks:
                for slot in "ab":
                    path = folder / f"p{rank:03d}_{slot}.txt"
                    if path.exists():
                        continue
                    record = responses[sample[rank][slot]]
                    prompt = " ".join(record["prompt"].split())
                    path.write_text(
                        f"PROMPT: {prompt}\nMINUTES:\nNOTES:\n{SEPARATOR}\n{record['response']}\n",
                        encoding="utf-8",
                    )
                    written += 1
            print(f"{folder}: {written} files created, {2 * len(ranks) - written} already there")


def cmd_check(args):
    responses, sample = load_responses(), load_sample()
    problems = 0
    for name in ANNOTATORS + SECOND_ANNOTATIONS:
        if args.annotator and name != args.annotator:
            continue
        finished, progress = [], []
        for folder in sorted(p for p in (ROOT / name).glob("*") if p.is_dir()):
            done = total = 0
            for path in sorted(folder.glob("p*_[ab].txt")):
                rank, slot = int(path.stem[1:4]), path.stem[-1]
                original = responses[sample[rank][slot]]
                total += 1
                try:
                    header, body = read_annotation_file(path)
                    text, spans = parse_annotated(body)
                    spans = spans_in_original(text, spans, original["response"])
                    cut = [s["text"] for s in spans if cuts_word(original["response"], s["start"])
                           or cuts_word(original["response"], s["end"])]
                    if cut:
                        raise ValueError(f"mark whole words; these spans start or end inside a word: {cut}")
                    missing = [s["text"] for s in spans if s["type"] in ("entity", "relation") and not s["correction"]]
                    if missing:
                        raise ValueError(f"entity and relation errors need a <mark> correction: {missing}")
                    try:
                        minutes = float(header["MINUTES"]) if header.get("MINUTES") else None
                    except ValueError:
                        raise ValueError(f"MINUTES must be a number, found {header['MINUTES']!r}") from None
                except ValueError as error:
                    problems += 1
                    print(f"ERROR        {path}: {error}")
                    continue
                counts = collections.Counter(s["type"] for s in spans)
                summary = ", ".join(f"{t} {counts[t]}" for t in TYPES if counts[t]) or "no errors marked"
                if minutes is None:
                    state = "in progress " if spans else "not started "
                else:
                    state = "finished    "
                    done += 1
                    finished.append({
                        "item": path.stem,
                        "round": folder.name,
                        "rank": rank,
                        "response_id": original["response_id"],
                        "generator": original["generator"],
                        "prompt_id": original["prompt_id"],
                        "annotator": name,
                        "spans": spans,
                        "minutes": minutes,
                        "notes": header.get("NOTES") or None,
                    })
                if state.strip() != "not started" or args.all:
                    print(f"{state} {path}: {summary}" + (f", {minutes:g} min" if minutes is not None else ""))
            progress.append(f"{folder.name} {done}/{total}")
        out_path = LABELS / f"{name}.jsonl"
        if finished or out_path.exists():
            LABELS.mkdir(parents=True, exist_ok=True)
            with out_path.open("w", encoding="utf-8") as handle:
                for row in finished:
                    handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        spans = sum(len(row["spans"]) for row in finished)
        minutes = sum(row["minutes"] for row in finished)
        print(f"{name}: finished {', '.join(progress) or 'no files'}; {spans} error spans, {minutes:g} minutes"
              + (f" -> {out_path}" if finished else ""))
    if problems:
        sys.exit(f"{problems} file(s) need fixing")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("sample", help="draw annotation/sample.jsonl (already done)").set_defaults(run=cmd_sample)
    for name, run, text in (("plan", cmd_plan, "show who annotates which prompts"),
                            ("make", cmd_make, "create the annotation files; existing files are kept")):
        command = commands.add_parser(name, help=text)
        command.add_argument("--last", type=int, default=LAST_RANK, help="last rank of the main round")
        command.set_defaults(run=run)
    check = commands.add_parser("check", help="validate annotation files and export finished ones")
    check.add_argument("--annotator", choices=ANNOTATORS + SECOND_ANNOTATIONS, help="only this folder")
    check.add_argument("--all", action="store_true", help="also list files that are not started")
    check.set_defaults(run=cmd_check)
    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()

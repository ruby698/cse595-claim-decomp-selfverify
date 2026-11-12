#!/usr/bin/env python3
"""Download the FAVA human annotations and convert them to span-level JSONL.

FAVA marks errors inline, e.g.

    ... published by <entity><delete>Faber and Faber</delete><mark>Viking Press</mark></entity> ...

`<delete>` wraps the erroneous text of the response, `<mark>` holds the
annotator's correction (not part of the response), and the enclosing tag is
the error type.

Outputs (under --out-dir, default ./data):
    raw/fava_annotations.json          original file from the Hugging Face Hub
    processed/fava_annotations.jsonl   one line per annotation record
    processed/fava_prompts.jsonl       unique prompts, for generating new responses

Things this script handles that are easy to get wrong:
  * The response text is rebuilt from `annotated`, not taken from `output`.
    In some records the two fields hold different responses, and span offsets
    are only meaningful against the annotated text.
  * The 460 records cover far fewer unique responses; many responses were
    annotated by several people. `response_id` groups those annotations.
  * Some span boundaries cut through a word (offset drift in the released
    data). Those spans get `misaligned: true` so they can be repaired or dropped.

Standard library only: python scripts/prepare_fava.py
"""
import argparse
import collections
import hashlib
import json
import re
import urllib.request
from pathlib import Path

URL = "https://huggingface.co/datasets/fava-uw/fava-data/resolve/main/annotations.json"
TAG = re.compile(r"<(/?)([a-z_]+)>")
STRUCTURAL = ("delete", "mark")


def parse_annotated(annotated):
    """Return (response_text, spans); span offsets index into response_text."""
    pieces, length, spans, stack, pos, current = [], 0, [], [], 0, None

    def emit(chunk):
        nonlocal length
        if "mark" in stack:
            if current is not None:
                current["correction"] += chunk
        else:
            pieces.append(chunk)
            length += len(chunk)

    for match in TAG.finditer(annotated):
        emit(annotated[pos:match.start()])
        pos = match.end()
        closing, tag = match.group(1), match.group(2)
        if closing:
            if not stack or stack[-1] != tag:
                raise ValueError(f"unbalanced </{tag}>")
            stack.pop()
            if tag == "delete":
                current["end"] = length
        else:
            if tag == "delete":
                error_type = next((t for t in reversed(stack) if t not in STRUCTURAL), "untyped")
                current = {"type": error_type, "start": length, "end": None, "correction": ""}
                spans.append(current)
            stack.append(tag)
    emit(annotated[pos:])
    if stack:
        raise ValueError(f"unclosed tags: {stack}")

    text = "".join(pieces)
    for span in spans:
        span["text"] = text[span["start"]:span["end"]]
        span["correction"] = span["correction"].strip() or None
        span["misaligned"] = cuts_word(text, span["start"]) or cuts_word(text, span["end"])
    return text, spans


def cuts_word(text, index):
    """True if `index` falls between two alphanumeric characters."""
    return 0 < index < len(text) and text[index - 1].isalnum() and text[index].isalnum()


def squash(text):
    return re.sub(r"\s+", "", text)


def short_hash(*parts):
    return hashlib.sha1("\x1f".join(parts).encode("utf-8")).hexdigest()[:10]


def write_jsonl(path, rows):
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--out-dir", type=Path, default=Path("data"))
    args = parser.parse_args()

    raw_path = args.out_dir / "raw" / "fava_annotations.json"
    processed = args.out_dir / "processed"
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    processed.mkdir(parents=True, exist_ok=True)

    if not raw_path.exists():
        print(f"downloading {URL}")
        urllib.request.urlretrieve(URL, raw_path)
    records = json.loads(raw_path.read_text(encoding="utf-8"))

    rows, prompts = [], {}
    for index, record in enumerate(records):
        text, spans = parse_annotated(record["annotated"])
        rows.append({
            "annotation_id": f"fava-{index:04d}",
            "response_id": short_hash(record["model"], squash(text)),
            "model": record["model"],
            "dataset": record["dataset"],
            "subject": record["subject"],
            "prompt": record["prompt"],
            "response": text,
            "spans": spans,
            # False when `output` in the raw file is a different response than the annotated one.
            "output_field_matches": squash(text) == squash(record["output"]),
        })
        prompts.setdefault(record["prompt"], {
            "prompt_id": short_hash(record["prompt"]),
            "prompt": record["prompt"],
            "dataset": record["dataset"],
            "subject": record["subject"],
        })

    write_jsonl(processed / "fava_annotations.jsonl", rows)
    write_jsonl(processed / "fava_prompts.jsonl", prompts.values())

    by_response = collections.defaultdict(list)
    for row in rows:
        by_response[row["response_id"]].append(row)
    all_spans = [span for row in rows for span in row["spans"]]
    per_model = collections.Counter(group[0]["model"] for group in by_response.values())
    print(f"annotation records     : {len(rows)}")
    print(f"unique responses       : {len(by_response)} {dict(per_model)}")
    print(f"  with >=2 annotations : {sum(len(g) > 1 for g in by_response.values())}")
    print(f"  with an error span   : {sum(any(r['spans'] for r in g) for g in by_response.values())} (any annotator), "
          f"{sum(all(r['spans'] for r in g) for g in by_response.values())} (all annotators)")
    print(f"unique prompts         : {len(prompts)}")
    print(f"error spans            : {len(all_spans)}")
    print(f"  with a correction    : {sum(s['correction'] is not None for s in all_spans)}")
    print(f"  misaligned boundary  : {sum(s['misaligned'] for s in all_spans)}")
    print(f"  by type              : {dict(collections.Counter(s['type'] for s in all_spans).most_common())}")
    print(f"records where `output` differs from the annotated text: {sum(not r['output_field_matches'] for r in rows)}")
    print(f"wrote {processed / 'fava_annotations.jsonl'} and {processed / 'fava_prompts.jsonl'}")


if __name__ == "__main__":
    main()

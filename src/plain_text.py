#!/usr/bin/env python3
"""Convert the generated responses from Markdown to plain text (optional).

    python src/plain_text.py

Reads results/responses/<generator>.jsonl and writes
results/responses_plain/<generator>.jsonl, where `response` is plain text.

Annotation and claim extraction use the raw output in results/responses/, not
this. The plain text is only for a robustness check: does claim extraction
change when the Markdown is removed?

Conversion rules:
  * One line per heading, paragraph, list item, table row, or line of code.
  * Emphasis, heading, bullet, block-quote, and rule markers are removed.
    The numbers of a numbered list are kept.
  * A table row becomes "Header: cell; Header: cell", so it can be read alone.
  * A link becomes its text, followed by the URL in parentheses if they differ.

The script fails if any word of the raw response is missing from the plain text.
"""
import argparse
import collections
import json
import re
from pathlib import Path

from markdown_it import MarkdownIt

MARKDOWN = MarkdownIt("commonmark").enable(["table", "strikethrough"])
WORD = re.compile(r"[^\W_]+")


def inline_text(token):
    """Text of an inline token; a hard line break becomes a newline."""
    parts, link_start, href = [], 0, None
    for child in token.children or []:
        if child.type in ("text", "code_inline", "html_inline", "image"):
            parts.append(child.content)
        elif child.type == "softbreak":
            parts.append(" ")
        elif child.type == "hardbreak":
            parts.append("\n")
        elif child.type == "link_open":
            link_start, href = len(parts), child.attrs.get("href")
        elif child.type == "link_close":
            if href and href != "".join(parts[link_start:]).strip():
                parts.append(f" ({href})")
    return "".join(parts)


def to_plain_text(markdown):
    lines = []
    marker = ""          # number of a numbered-list item, waiting for the item's first line
    header, row, in_header, body_rows = [], None, False, 0

    def emit(text, keep_indent=False):
        nonlocal marker
        for line in text.split("\n"):
            line = line.rstrip() if keep_indent else re.sub(r"\s+", " ", line).strip()
            if line.strip():
                lines.append(marker + line)
                marker = ""

    for token in MARKDOWN.parse(markdown):
        kind = token.type
        if kind == "list_item_open":
            marker = f"{token.info}{token.markup} " if token.info else ""
        elif kind == "list_item_close":
            marker = ""
        elif kind == "inline":
            if row is None:
                emit(inline_text(token))
            else:
                row.append(re.sub(r"\s+", " ", inline_text(token)).strip())
        elif kind in ("fence", "code_block", "html_block"):
            emit(token.content, keep_indent=True)
        elif kind == "table_open":
            header, body_rows = [], 0
        elif kind == "thead_open":
            in_header = True
        elif kind == "thead_close":
            in_header = False
        elif kind == "tr_open":
            row = []
        elif kind == "tr_close":
            if in_header:
                header = row
            else:
                body_rows += 1
                emit("; ".join(f"{name}: {cell}" if name else cell for name, cell in zip(header, row) if cell))
            row = None
        elif kind == "table_close" and body_rows == 0:
            emit("; ".join(cell for cell in header if cell))
    return "\n".join(lines)


def missing_words(markdown, plain):
    """Words that occur more often in the raw response than in the plain text.

    Counts are compared, not order, because table rows are rearranged.
    """
    lost = collections.Counter(WORD.findall(drop_repeated_markup(markdown)))
    lost.subtract(WORD.findall(plain))
    return sorted(word for word, count in lost.items() if count > 0)


def drop_repeated_markup(markdown):
    """Remove markup that contains words but adds no content.

    That is the language name after a code fence (```python) and the target of
    a link whose text is the same URL ([https://a.b](https://a.b)).
    """
    markdown = re.sub(r"^(\s*```)\w+\s*$", r"\1", markdown, flags=re.M)
    return re.sub(r"\[([^\]]+)\]\(\1\)", r"\1", markdown)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--in-dir", type=Path, default=Path("results/responses"))
    parser.add_argument("--out-dir", type=Path, default=Path("results/responses_plain"))
    args = parser.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    for in_path in sorted(args.in_dir.glob("*.jsonl")):
        out_path = args.out_dir / in_path.name
        count = 0
        with out_path.open("w", encoding="utf-8") as handle:
            for line in in_path.open(encoding="utf-8"):
                record = json.loads(line)
                plain = to_plain_text(record["response"])
                lost = missing_words(record["response"], plain)
                if lost:
                    raise SystemExit(f"{record['response_id']}: words lost in conversion: {lost[:10]}")
                handle.write(json.dumps({
                    "response_id": record["response_id"],
                    "generator": record["generator"],
                    "prompt_id": record["prompt_id"],
                    "prompt": record["prompt"],
                    "dataset": record["dataset"],
                    "subject": record["subject"],
                    "response": plain,
                    "finish_reason": record["finish_reason"],
                }, ensure_ascii=False) + "\n")
                count += 1
        print(f"{in_path} -> {out_path} ({count} responses)")


if __name__ == "__main__":
    main()

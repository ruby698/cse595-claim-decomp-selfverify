# Instructions: which claims state the marked error?

## Task

`items.jsonl` has 140 items, one per line. For each item, list the claims that state the marked error. Write your answers to `answers_<your name>.jsonl` in this folder, for example `answers_gemini.jsonl`.

An item has these fields:

| Field | Content |
|---|---|
| `id` | The item's name |
| `response` | A text written by a language model. One passage is wrapped in `[[` and `]]`. An annotator marked this passage as a factual error. |
| `error_type` | The annotator's label for the error (see below) |
| `correction` | The annotator's correction, or `null` |
| `claims` | Numbered statements that a tool extracted from the whole response |

## What "states the marked error" means

Judge what a claim says, not whether it is true. Do not look anything up.

- **The passage is a wrong detail** (a name, number, date, place, or linking word). A claim states the error if it asserts the same wrong detail about the same thing.
  - A claim about the same subject that leaves the detail out does not state it.
  - A claim that has the same word or number for a different thing does not state it, for example another row of a table or another item of a list.
  - A claim that gives the corrected value does not state it.
  - If the passage is a wrong name for a thing, a claim that uses this name for the same thing states the error, whatever else the claim says.
  - If the passage is one item of a list or one cell of a table, the error is what the item or cell says about its heading or its row. A claim states it if it asserts that about the same heading or row, also when the claim names other items with it.
- **The passage is a whole statement.** A claim states the error if it asserts the statement or a part of what the statement says.
  - A claim about the same subject whose content comes from another sentence does not.
  - A part that the correction leaves unchanged is not the error. A claim that asserts only such a part does not state it.
- **`invented`:** the passage is about something that does not exist. A claim that says anything about that thing states the error.
- **`subjective`:** the passage is an opinion presented as fact. A claim states the error only if it repeats the opinion. A neutral version of the sentence without the opinion does not.
- **The same error can appear several times in a response.** A claim that asserts the same wrong fact about the same thing counts, also when its wording comes from another occurrence.

The list can be empty: often no claim states the error.

The types: `entity` (a wrong name, number, date, or place), `relation` (a wrong link between correct items), `contradictory` (a false statement), `invented` (about something that does not exist), `subjective` (an opinion stated as fact), `unverifiable` (a factual statement that could not be checked).

## Example

```
response:  The Eiffel Tower was completed in [[1899]] for the World's Fair. It is 330 m tall.
error_type: entity      correction: 1889
claims:    1. The Eiffel Tower was completed in 1899.
           2. The Eiffel Tower was built for the World's Fair.
           3. The Eiffel Tower is 330 m tall.
```

The answer is `[1]`. Claim 2 comes from the same sentence but leaves the year out. If claim 1 read "The Eiffel Tower was completed in 1889", the answer would be `[]`.

## Output

One line per item, for all 140 items:

```
{"id": "fava-001", "claims": [3, 7]}
{"id": "fava-002", "claims": []}
```

Use the numbers in front of the claims.

## Rules

- Read each item and decide. Do not write a program that matches words; the purpose is a judgement that a word-matching program cannot make.
- Work alone. Do not open another `answers_*.jsonl` file, the folder of an earlier round, or the project repository.
- If an item is unclear, give your best answer. Do not skip items.

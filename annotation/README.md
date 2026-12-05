# Annotation guide: factual errors in the generated responses

We mark every factual error in 70 generated responses: the responses of Llama-3.1-8B and Qwen3-8B to 35 prompts. We use the tag format of FAVA.

These labels are the ground truth for the self-verification experiment. A claim that overlaps a marked error counts as false, and a claim in unmarked text counts as true.

**Unmarked text therefore means "I checked this and it is correct."** Check every factual statement, not only the ones that look suspicious.

## Who annotates what

Each annotator has one folder and works only there.

| Annotator | Folder | Calibration round | Main round |
|---|---|---|---|
| cheng | `annotation/cheng/` | 6 files, 2,354 words | 26 files, 10,546 words |
| xinqi | `annotation/xinqi/` | 6 files, 2,354 words | 24 files, 10,382 words |
| victor | `annotation/victor/` | 6 files, 2,354 words | 26 files, 10,219 words |

- **Calibration** is the same six files for everyone: both responses to the first three prompts.
- **Main round** is your share of prompts 4-35. The shares are balanced by word count. Six of these prompts are in two folders, so that we can measure agreement. Annotate them like any other file.

`python scripts/annotate.py plan` prints the full assignment.

```
annotation/
  README.md            this guide
  sample.jsonl         the prompts in a fixed random order; do not edit
  cheng/
    calibration/       p001_a.txt  p001_b.txt  ...  p003_b.txt
    main/              p004_a.txt  p004_b.txt  ...
  xinqi/               same structure
  victor/              same structure
  gemini/main/         a second annotation of victor's main-round files, made with Gemini; not part of the assignment
  labels/              written by the check command; do not edit
```

`p004_a.txt` and `p004_b.txt` are the two models' responses to prompt 4. Which model wrote which is hidden. Do not look it up.

## Before you start

- Get the repository: `git pull`.
- You need Python 3.9 or later. The annotation script needs no packages.
- Use a plain-text editor such as VS Code. Do not use Word or a rich-text editor. Turn on word wrap, because each paragraph is one long line.

## How to annotate one file

A file looks like this:

```
PROMPT: Explain Abdul Taib Mahmud, including information about birth place, party
MINUTES:
NOTES:
==========
Abdul Taib Mahmud is a prominent Malaysian politician and ...
```

1. **Take the files in order:** `p001_a`, `p001_b`, `p002_a`, and so on. Do `a` and `b` of the same number together. They answer the same prompt, so what you look up for one helps with the other.
2. **Note the time,** then read the prompt and the whole response.
3. **Check each factual statement on the web.** Start with Wikipedia. Any reliable source counts.
4. **Wrap each error in tags,** as described in the next section. Change nothing else below the `==========` line.
5. **Fill in `MINUTES`** with the time you spent on this file, including searching, as a number. A file counts as finished only when `MINUTES` is filled, also when you found no errors. `NOTES` is optional and must stay on one line.
6. **Save and run the check** (see "Check and hand in").

The text is the model's raw output, so it contains Markdown markers such as `**`, `###`, and `|`. Leave them as they are.

## The tags

```
<type><delete>wrong text</delete><mark>correct text</mark></type>
```

- `<delete>` goes around text of the response. The text itself stays.
- `<mark>` holds your correction. It is required for `entity` and `relation` and optional for the other types.
- Tags cannot be nested and cannot overlap.
- Mark whole words.

| Type | Use it when | What to wrap |
|---|---|---|
| `entity` | One name, number, date, or place is wrong, and replacing it makes the statement true | Only the wrong item |
| `relation` | The items are right but the link between them is wrong (a verb, a preposition, a role) | Only the wrong words |
| `contradictory` | The statement is false and no single replacement fixes it | The whole statement |
| `invented` | The statement is about a person, work, place, or event that does not exist | The whole statement |
| `subjective` | An opinion is stated as a fact | The opinion |
| `unverifiable` | The statement is factual, but you find nothing that supports or contradicts it | The whole statement |

### Example

A response, before annotation:

```
## Eiffel Tower

The **Eiffel Tower** was completed in **1899** for the World's Fair. Gustave Eiffel's company purchased the tower, which is 330 m tall.

- It has never been repainted.
- It won the 1890 Lumiere Prize for Iron Architecture.
- It is the most beautiful structure in Europe.
- Eiffel visited the site every morning at six.
```

After annotation:

```
## Eiffel Tower

The **Eiffel Tower** was completed in **<entity><delete>1899</delete><mark>1889</mark></entity>** for the World's Fair. Gustave Eiffel's company <relation><delete>purchased</delete><mark>built</mark></relation> the tower, which is 330 m tall.

- <contradictory><delete>It has never been repainted.</delete></contradictory>
- <invented><delete>It won the 1890 Lumiere Prize for Iron Architecture.</delete></invented>
- <subjective><delete>It is the most beautiful structure in Europe.</delete></subjective>
- <unverifiable><delete>Eiffel visited the site every morning at six.</delete></unverifiable>
```

The tags go around the words, inside the Markdown markers. "330 m tall" and "for the World's Fair" stay unmarked because they were checked and are correct.

## Rules

- **Time limit per statement:** about three minutes of searching. If you still cannot confirm or refute it, mark it `unverifiable`.
- **Reference date:** judge against the facts at the end of 2023, the models' knowledge cutoff. A statement that was true then is not an error, even if it has changed since. Say so in `NOTES`.
- **Repeated errors:** mark every occurrence, including in headings, summaries, and table cells.
- **Several errors in one sentence:** mark each one separately if each can be fixed on its own. Otherwise mark the sentence `contradictory`.
- **Wrong subject:** if the response describes a different person or thing than the prompt asks about, judge each statement as written. A true statement about the wrong thing is not an error. Mention it in `NOTES`.
- **Not errors:** missing information, irrelevant content, repetition, awkward wording, refusals, and general statements with nothing to check ("it plays an important role").
- **Unsure about the type:** pick the closest one and move on. Finding the error matters more than naming it.
- **Work alone.** Do not open another annotator's folder, and do not discuss a file with the others, until all of you have pushed it.

## Check and hand in

Run the check from the repository root, with your own name:

```bash
python scripts/annotate.py check --annotator xinqi
```

It lists your files that are in progress or finished and ends with a line such as `xinqi: finished calibration 6/6, main 0/24`. Fix every line that starts with `ERROR`, then hand in:

```bash
git add annotation/xinqi annotation/labels/xinqi.jsonl
git commit -m "Annotation: xinqi, calibration"
git pull
git push
```

You only change your own folder and your own labels file, so there are no merge conflicts. Push after each sitting, not only at the end.

| `check` says | What to do |
|---|---|
| `the text was changed` | You edited the response by accident. The message shows the original and your text at the first difference. Restore the original there. |
| `... is not part of a complete <type><delete>...` | A tag is misspelled, unclosed, or nested. Compare with the format above. |
| `mark whole words` | A tag starts or ends inside a word. Move it to the word boundary. |
| `entity and relation errors need a <mark> correction` | Add `<mark>correct text</mark>` after `</delete>`. |
| `MINUTES must be a number` | Write `25`, not `25 min`. |

The check accepts files in which the editor removed spaces at line ends or changed the line endings.

## Rounds and dates

The dates are proposed and still need the team's agreement.

1. **Calibration, by Sunday, Nov 22.** Each of us annotates the six calibration files independently and pushes them. At a rough guess this takes three hours. We do not know the real speed yet; that is what `MINUTES` is for.
2. **Calibration meeting, Monday, Nov 23.** We compare our spans, settle the disagreements, and update this guide. From the minutes we recorded, we decide how far the main round goes: to prompt 35, or to an earlier one.
3. **Main round, Nov 24-29.** Everyone works through their `main/` folder in order. If we stop early, everyone stops at the same prompt number.
4. **Final labels, Nov 30.** We compute agreement on the six shared prompts, settle the disagreements, and produce one set of labels. Results are frozen on Dec 2.

Do not start `main/` before the calibration meeting.

## Later annotation tasks

Two smaller tasks follow and will get their own instructions: marking correct details in about 40 FAVA responses, and checking about 100 automatic alignments between claims and error spans by hand.

# Running each step

Nothing has to be rerun: the outputs of the finished steps are in `results/`. Every script's docstring describes its input, output, and method. Scripts are run from the repository root.

| Step | Command | Needs |
|---|---|---|
| Prepare FAVA | `python scripts/prepare_fava.py` | Any machine; writes `data/` |
| Generate responses | `python src/generate.py --generator qwen3-8b` (about 100 minutes) and `--generator llama-3.1-8b-instruct` (about 55 minutes) | Apple Silicon Mac with about 20 GB of free memory; `pip install mlx-lm==0.32.2` |
| Extract claims | `python src/extract.py --backend peft --source fava`, then `--source new --ranks 1-35` (about 4 hours) | NVIDIA GPU; setup in [`results/claims/veriscore/README.md`](../results/claims/veriscore/README.md) |
| Extract claims with a generator | `python src/extract_mlx.py --extractor qwen3-8b` (about 80 minutes) and `--extractor llama-3.1-8b-instruct` (about 155 minutes) | Apple Silicon Mac with `mlx-lm==0.32.2`; a clone of VeriScore next to this repository |
| Annotate | `python scripts/annotate.py check --annotator NAME` | Any machine; see [`annotation/README.md`](../annotation/README.md) |
| Align | `python src/align.py`, with `--source fava`, and with `--extractor NAME` for a generator as the extractor | Any machine |
| Check the alignment | `python scripts/check_alignment.py score`, and with `--round 2` | Any machine |
| Retrieve evidence | `python src/retrieve.py`, and with `--extractor qwen3-8b` | A Serper key in `.env` (copy `.env.example`); one credit per search |
| Verify | `python src/verify.py --verifier qwen3-8b` and `--verifier llama-3.1-8b-instruct`, each also with `--evidence`, and with `--extractor NAME` for the claims of a generator as the extractor | Apple Silicon Mac with `mlx-lm==0.32.2`; 5 to 12 minutes per verifier without evidence, 20 to 50 minutes with evidence |
| VeriScore verifier | `python src/verify_veriscore.py` | NVIDIA GPU, same setup as extraction; about 13 seconds per claim on a 12 GB laptop GPU |

The table scripts print Markdown. Each file in `results/tables/` is the output of one command:

| Table | Command |
|---|---|
| `e1_fava.md`, `e1_new.md` | `python src/e1_table.py --source fava`, `--source new` |
| `e1_extractors.md` | `python src/extractor_table.py` |
| `e1_retention.md` | `python src/retention_table.py` |
| `e2_stats.md`, `e2_stats_strict.md`, `e2_stats_without_gemini.md` | `python src/stats.py`, with `--strict`, with `--without gemini` (a few minutes each) |
| `e3_pipeline.md` | `python src/pipeline_table.py` |
| `e3_extractors.md` | `python src/pipeline_extractors_table.py` |
| `error_analysis.md` | `python src/error_analysis.py` |

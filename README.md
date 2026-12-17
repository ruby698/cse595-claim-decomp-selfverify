# Claim Decomposition and Self-Verification for Long-Form Factuality Checking

CSE 595 (Fall 2026) final project, Team 15: Xinqi Zhang, Cheng Yang, and Victor Pan.

Factual evaluation metrics such as FActScore and VeriScore assess long-form responses in two stages: first, an extractor breaks the response down into individual "claims," and then a verifier evaluates each claim. The final score is the proportion of claims deemed "true." We conducted an audit of the VeriScore implementation, using as test cases responses that had been explicitly annotated with factual errors. An annotated error should come out of this pipeline as a "false" claim; our objective was to determine at which stage these errors were "lost," that is, failed to be identified.

1. **Extraction.** Does a marked error still remain in a claim, is it dropped, or is it rewritten into a correct statement? Does this depend on the extractor, and does it matter if the extractor is the model that wrote the response?
2. **Verification.** Does a verifier miss more false claims when they come from its own responses than when they come from another model's? Does retrieved evidence change this?
3. **Both stages together.** Of the marked errors, how many does the whole pipeline catch, which stage loses more of them, and how far is the reported score from the annotated one?

## How to read this repository

Start with [`docs/results.md`](docs/results.md). It answers the three questions, with tables, examples, and limits.

| Folder | What is in it |
|---|---|
| [`docs/`](docs) | [`results.md`](docs/results.md): the results. [`data.md`](docs/data.md): the data and the method. [`running.md`](docs/running.md): the command for each step |
| [`annotation/`](annotation) | The errors we marked in 70 responses: the [guide](annotation/README.md), one folder per annotator, and the exported labels in `labels/` |
| [`results/`](results) | The output of every step, listed below |
| [`src/`](src) | The pipeline steps and the scripts that make the tables. The docstring of each script explains what it does |
| [`scripts/`](scripts) | Tools for preparing FAVA, annotating, and checking the alignment |

The folders in `results/` follow the order of the pipeline:

| Folder | What is in it |
|---|---|
| [`responses/`](results/responses) | The 300 responses that Llama-3.1-8B and Qwen3-8B wrote; 70 of them are annotated |
| [`claims/`](results/claims) | The claims from each of the three extractors |
| [`alignment/`](results/alignment) | Which claims state which marked errors: each error is kept or dropped, each claim is true or false |
| [`evidence/`](results/evidence) | The saved search results for the claims |
| [`verdicts/`](results/verdicts) | What each verifier said about each claim, with and without evidence |
| [`tables/`](results/tables) | The final tables |

To follow one response through the pipeline, search `results/` for its `response_id`, for example `qwen3-8b-9dc3e7a937`. Search results are stored by the text of the claim instead.

## Acknowledgments

Built on [FAVA](https://huggingface.co/datasets/fava-uw/fava-data) (Mishra et al., 2024) and [VeriScore](https://github.com/Yixiao-Song/VeriScore) (Song et al., 2024).

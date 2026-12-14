# Tests

Every check of the project lives here, so one command tells you which assumptions still hold.

```bash
uv run pytest            # unit, end-to-end, and assumption checks on the newest saved eval results
uv run pytest --slow     # also the performance checks (builds a 20,000-file folder, ~30 s)
uv run pytest --live     # first runs the evals with your configured model (costs tokens, ~25 min)
uv run pytest --all      # all of the above
```

Pass means the claim still holds; a failure flags it, and its message gives the measured value.
A skip says what is missing to run it (for example "pass --results FILE"). Skips and failures
are listed at the end of every run.

| Folder | What it checks | Needs |
|---|---|---|
| `unit/` | each module with fake models, search and pages, in one process; search by meaning with a fake model, plus the real one on the eval folder under `--slow` | nothing (seconds) |
| `e2e/` | the real `retriever` command against fake model, search and web servers (`e2e/fake_services.py`): settings, retries, page reading, the answer check, folder commands, JSON output | nothing (~10 s) |
| `perf/` | a big folder is indexed, refreshed and searched in time, with keywords only and with search by meaning | `--slow` (downloads the 30 MB search model once) |
| `assumptions/` | the measured claims in docs/history.md and ROADMAP.md (accuracy, tokens, calls, time, answer check cost, files-first routing), each its own test | eval results: `--live`, `--results FILE`, or the newest in `evals/results/` |

## Assumption checks

Run on the newest results in `evals/results/` (one for `evals/questions.jsonl`, one for
`evals/folder_questions.jsonl`), on files you pass, or on a fresh run:

```bash
uv run pytest tests/assumptions --results evals/results/20261212-101500.json
uv run pytest tests/assumptions --live
uv run pytest tests/assumptions --baseline old-results.json   # compare with an older version
```

`--live` runs both question sets at quick depth, one model call at a time (safe on small rate
limits). The thresholds are in each test with the measurement they came from.

## Adding checks

Every new feature, fix or measured claim adds its check here in the same change:

- a bug fixed: a test that fails without the fix;
- a measured claim (ROADMAP.md, docs/history.md) ("search is fast", "the answer check costs under 400 tokens"): a test in
  `assumptions/` or `perf/` with the measured value and the limit in its docstring;
- a one-off script that checked something (a benchmark, a fake server): turned into a test
  rather than left in a scratch folder.

CI runs `uv run pytest` on Linux, macOS and Windows, plus `--slow` on Linux.

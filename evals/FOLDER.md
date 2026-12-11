# Test folder for the evals

Notes of a made-up company, Halvorsen Kite Works, used by `evals/folder_questions.jsonl`. This note lives outside the folder so it is not indexed.
The company, its people and its numbers are invented, so a correct answer about them can only
come from these files, never from the web or the model's memory. Some questions also need a
web fact that these files do not contain (for example a country or an inventor).

Rules when editing: never mention Norway, Portugal, Wallace Carothers or 1969 here; the
questions that need the web depend on it.

Two of the "both" questions, `both-country` and `both-trip-country`, need a fact from the
files (the city) looked up on the web. The default `file_privacy=strict` never sends words from
your files to a search engine, so these two are expected to miss the web part. Run them a second
time with `RETRIEVER_FILE_PRIVACY=off` to measure the bridging itself.

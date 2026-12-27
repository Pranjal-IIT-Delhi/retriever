# Configuration

retriever works with no configuration. This page lists every setting for when you want to change something.

## Where settings come from

From lowest to highest priority:

1. The user config file written by `retriever setup`:
   - Linux: `~/.config/retriever/config.env` (or `$XDG_CONFIG_HOME/retriever/config.env`)
   - macOS: `~/Library/Application Support/retriever/config.env`
   - Windows: `%APPDATA%\retriever\config.env`
   - Anywhere else: set `RETRIEVER_CONFIG_DIR`
2. A `.env` file in the current folder
3. Environment variables
4. Command-line flags such as `--budget`

Every setting is named `RETRIEVER_` plus the name below, in capitals: `max_llm_calls` is `RETRIEVER_MAX_LLM_CALLS`. Lists are written as JSON, for example `RETRIEVER_SEARCH_PROVIDERS='["brave","ddgs"]'`.

`retriever doctor` shows which config file is in use and checks each part of the setup.

## Changing settings from the terminal

Settings can be seen and changed without editing a file, in two ways. Both write the same user config file as `retriever setup`.

**The console.** Run `retriever` with no question. It opens with one line: ask a question, press Enter for your settings and tests, or Ctrl+C to leave (typing `exit` or `q` works too). Each question is drawn in a box of its own, its steps and page cards while it runs, then the answer, so the next question starts a new box below it. Test runs box each question the same way, one question at a time; the parallel work is inside a question (its searches and page reading). When a question ends, its box shows the question, the sites tried (one line each: ★ gave a passage, ✓ read, ⛔ blocked), the passage the ranker put first with its site (and the passage that states the expected value, when that is a later one), the expected answer with found or not, and, with the model on, its answer and the quote it cites. The border is green, red or yellow for the outcome. While a question runs, every line of its box is cut to the box's width rather than wrapped, so the box redraws in place however long the question. Boxes are at most 118 columns wide. With `mock_llm` on, a question asked in the console shows the same box: the top passage in full and the others one line each.

**The menu.** Enter on an empty line (or `guide`, `menu`, `help`) opens a menu in place: search with, model, mode, budget and sources, each with its value now, then Tests. Up and Down move. Enter (or Right) opens a row's choices just below it, with the current one marked ●; Enter picks one and saves it to the config file at once, Esc closes them without a change. There is no save button. Search with lists Wikipedia, always searched, and the search APIs (brave, exa, tavily, jina): those whose key is set are ticked on or off with Space and kept with Enter, and one with no key can't be ticked. The ticked APIs and Wikipedia are the search, and the free search engines step in only while fewer than 2 ticked APIs answer (`paid_search` on, `web_scraping` auto); with none ticked, `paid_search` is turned off, so no paid key is used, not even to read pages with the Jina Reader. Ticking one turns it on again. Model lists mock first (search only, no model call: `mock_llm`), then the chat models your model server gives for your key (the configured address, or the first local server that answers), each with the context window and longest reply the server reports; Enter picks one, and picking a model turns mock off. Mock is the default while no model key is set and no model is picked. Tests has five lines. Test set: Enter lists the question sets in `evals/` with their sizes, to pick one. How many: a number from 1 to all of that set's questions, typed or changed with Left and Right; anything else is refused. Which ones: the first ones, or random (a different pick each run). Resume: the runs that stopped early, by name, with how many of their questions are done. Start: names the run (`first5_simpleqa`, `random10_verified`, `all20_simpleqa`) and what it uses, and Enter runs it with the settings above, the live page grid, then its report. The reranker and the free search engines are not in the menu: they keep their saved values, and `set rerank ...` or `engines ...` still change them. Esc leaves the menu for the prompt, where a line is a question. The menu reads keys itself (msvcrt on Windows, termios on Linux and macOS), so it works in Windows Terminal and PowerShell with nothing to install; when input is piped, `guide` prints the list of commands instead. A mouse click does nothing in it.

**Typed commands** still work, and `commands` lists them with the settings as they are now. Commands are plain words, with no slash:

```
› guide                         the menu (where input is piped: the settings and the commands)
› scraping off                  web scraping off for this session
› paid off                      no search API that charges is asked (exa, tavily, jina, brave)
› mock_llm on                   search only: search and read pages, never call the model
› engines yandex, bing          the free search engines
› budget large                  also: mode, rerank
› set retry_failed_pages off    any other setting (a list: a,b or JSON; a switch: on or off)
› show rerank                   one setting in full: value, default, where it comes from
› settings search               every setting whose name holds "search"
› providers                     which providers run first, which wait as the fallback, which are off and why
› How tall is the Eiffel Tower? research it with the settings as they are now
› save                          keep this session's changes in the config file
› test                          the question sets in evals/, then: test simpleqa (or test simpleqa 5, test simpleqa 5 random)
› test resume                   go on with the newest run that did not finish
```

**Running the question sets.** `test` lists the question sets in `evals/` with how many questions each holds; `test NAME` runs one (`test NAME 5`: its first 5; `test NAME 5 random`: any 5) with the console's settings as they are now, through the same code as `evals/run_evals.py`. While it runs, the live board shows each question's steps and its page grid (5 cards a row, 15 pages a question by default) as pages are tried. It ends in one report, the same for every set: each question gets exactly one outcome, counted in the same rows in the same order (correct, incorrect, needs review, no answer, not graded, failed), then the time, tokens and model calls per question. A set with no expected answers (the held-out set) counts its answers as not graded. With `mock_llm on` the set runs search only and the rows are found (a passage states the expected value), not found, no passages, not graded and failed. Results go to `evals/results/<set>-<time>.json` after every question; Ctrl+C stops the run and reports the questions that ended.

**Continuing a run.** A run that stops early can be continued, the same day or later: with Ctrl+C, a closed window, or when the model provider's limit is used up (a free plan's daily tokens, for example), which stops the run at that question instead of failing the rest. Press Enter, open Tests, then resume, and pick the run by its name; or type `test resume` for the newest one (`test continue` works too). It runs the questions that have no result or failed, with the model, mode, budget and search it started with (your own settings are not changed), adds them to the same results file and reports on all of them. `x` on a run there takes it off the list and keeps its results. A small `.unfinished` file beside the results holds the picked questions and those settings, never a key; it is removed when every question has a result.
 The sets are in the source checkout: run `retriever` from it, or set `RETRIEVER_EVALS_DIR` to its `evals` folder.

**Command or question?** A line is a command only when its first word is a command and the rest has that command's shape: `scraping`, `paid`, `mock_llm`, `budget`, `mode` and `rerank` alone or with one word; `test` alone, with a set's name (or `resume`), or with a set's name and a number, then `random` if you like; `engines` with engine names; `set` followed by a real setting's name; `show` with one setting's name; `write` with a file name; `add` and `remove` alone (the picker, or the menu at your files) or with paths that exist (a path with spaces in quotes, or alone), so "add salt to the soup" is a question; `guide`, `save`, `providers`, `folders`, `doctor`, `config` and `quit` alone. A line ending in `?` is always a question. Anything else is researched, so "set theory in one paragraph", "mode of transport in Delhi" and "guide to Rome for three days" are questions. Put `ask` in front to force a question (`ask guide`); the old `/scraping off` forms still work.

A change lasts for the session until `save`, and `guide` marks it with •. `reset NAME` drops a session change, `unset NAME` also removes it from the config file, `write FILE` saves the last answer, `doctor` checks the setup, `config` shows where settings are saved, and `quit` (or Ctrl+C on any system, Ctrl+D on Linux and macOS) leaves. Values are checked before they are taken: a value out of range, a choice a setting does not have, or an unknown search provider or free search engine is refused with what it takes. API keys are shown by their last four characters. Flags given with `retriever` (`--budget`, `--sources`, `--folder`) start the console as session changes. Tab completes commands, setting names and their choices on Linux and macOS; on Windows the console is the same without Tab completion.

**`retriever config`**, for scripts and one-off changes:

```bash
retriever config                         # every setting, its value and where it comes from
retriever config list scraping           # only those whose name holds "scraping"
retriever config get web_scraping
retriever config set web_scraping off    # checked, then saved to the config file
retriever config unset web_scraping      # back to the default
retriever config path
```

An environment variable or a `./.env` file still wins over the config file; both ways say so when a value you save is hidden by one.

## Model budget

`budget` (`small`, `standard`, `large`; default `standard`; `--budget` on the command line) sets the model's budgets below at once. A budget you set yourself always wins over the preset.

| Budget | small | standard | large |
|---|---|---|---|
| `max_llm_calls` | 20 | 50 | 120 |
| `max_run_tokens` | 40,000 | 120,000 | 300,000 |
| `max_subquestions` | 2 | 4 | 8 |
| `max_review_rounds` | 0 | 1 | 3 |
| `max_rounds` | 1 | 2 | 4 |

`max_rounds` applies to rounds mode only (below): the number of model calls, each a round; plan mode uses `max_subquestions` and `max_review_rounds` instead.

`max_run_tokens` counts input and output tokens as the model server reports them (hidden reasoning is part of the output, and the fixed prompt and schema are part of the input, although tokens used leave them out); research stops at 75% of it so the answer can still be written and checked (0: no limit). Budgets are limits, not decisions: the model still decides how many sub-questions (plan mode) or follow-up questions (rounds mode) a question needs, and a one-item plan or a one-round answer stays fast at any budget. "What each step costs" (under Language model) shows where the tokens go.

The budget does not change discovery (search, pages, passages), which is code and reads the same amount for every question. `RETRIEVER_DEPTH` and `--depth` (`quick`, `standard`, `thorough`), which used to set both, are gone; an old `RETRIEVER_DEPTH` line in a config file is ignored (`retriever setup` removes it).

## Discovery

A sub-question here is, in plan mode, each item of the plan; in rounds mode, the question in round 1 and each follow-up question in later rounds.

| Setting | Default | What it does |
|---|---|---|
| `pages_per_subquestion` | 5 | Pages read for each sub-question. The old quick depth read 3: on the saved SimpleQA fixtures it brought one answer fewer to the extractor than 5 (18 of 20 against 19; docs/history.md, working notes, Phase 6) |
| `passages_per_subquestion` | 8 | Passages sent to the extractor for each sub-question (quick read 6) |

## Language model

| Setting | Default | What it does |
|---|---|---|
| `llm_base_url` | empty | OpenAI-compatible endpoint. Empty: look for Ollama (:11434), LM Studio (:1234), llama.cpp (:8080) or vLLM (:8000) on this computer |
| `llm_model` | empty | Model id. Empty: the first chat model the server lists (embedding models are skipped). Picked in the console's menu, or with `retriever setup` or `retriever config set llm_model NAME`, and read from the config file only: `RETRIEVER_LLM_MODEL` in `./.env` or the environment is ignored, so it can't quietly override the pick |
| `llm_api_key` | `not-needed` | Key for hosted providers |
| `model_fallback` | `true` | Yes (the menu's "model fallback" row): when a fallback model is set below, each part of the question no source answered gets one plain call to it, with the question alone (no passages, nothing from your files), at most `fallback_max_calls` a question. Its text is shown in a block of its own, "From an external model, not checked against a source", never a citation, never counted as verified, never checked. Never asked when the question's premise does not hold or its subject was not found, and never in search-only mode. No: never asked, without removing the lines from `.env` |
| `fallback_llm_base_url` | empty | The fallback model's OpenAI-compatible server (put it in `.env`) |
| `fallback_llm_model` | empty | The fallback model's name there |
| `fallback_llm_api_key` | empty | Its key: keep it in `.env`, which git ignores |
| `fallback_max_calls` | 3 | At most this many fallback calls a question |
| `question_session` | `same` | How the console runs its questions. `same`: all in one session, an open model connection used again (it closes after 5 idle seconds). `new`: each question in a session of its own, with a new connection that is closed when it ends. Earlier questions are remembered either way: that is `follow_ups`. Also the menu's `session` row |
| `follow_ups` | `true` | In the console and `retriever web`, a question asked after an answer is a follow-up: one small model call rewrites it to stand alone ("when was it built?" becomes "When was the Eiffel Tower built?") and decides whether it needs a search, reworks the last answer, or is answered by facts the conversation already verified. `new` in the console, or "New conversation" on the page, starts over. `false`: every question stands alone |
| `carried_facts` | 8 | A follow-up carries at most this many facts verified earlier in the conversation, those the cross-encoder ranks highest against it (with the reranker off, the newest) |
| `page_cache_turns` | 3 | Pages read in the last this many turns stay in memory, never in a prompt; a follow-up chooses its passages from them as well as from its own search's pages |
| `page_cache_pages` | 60 | At most this many pages in that cache, the oldest dropped first |
| `llm_concurrency` | 4 | Model calls in flight at once (raise it for vLLM; Ollama serves `OLLAMA_NUM_PARALLEL` at a time) |
| `llm_timeout` | 180 | Seconds per model call |
| `llm_rate_limit_wait` | 300 | When the provider rate-limits (HTTP 429), all calls to it wait as long as it asks; this is the most one call will wait in total before giving up (for example when a daily quota is used up) |
| `structured_output` | `auto` | How a model is given the shape of its reply: `json_schema` (beside the messages), `strict` (beside them and enforced by the server), `json_object` (in the prompt), or `auto`: what a short check found to work the first time the model was used, kept in `model_formats`. If a server later refuses that, the next one is used |
| `model_formats` | `{}` | What `auto` found for each model, as `{"api.groq.com qwen/qwen3.8-27b": "strict"}`. Written by retriever, and replaced after two replies in a row that ignored it, or when the server refuses it; change an entry to choose yourself, or remove it to have the model checked again |
| `model_notes` | `{}` | What else was learned about each model, so that it is learned once: the options it refuses (`refuses`: `temperature`, `max_tokens`, reasoning settings), the largest schema it takes (`schema_properties`, `schema_characters`; larger ones go in the prompt), formats that failed once (`failed ...`), and the version of a local Ollama, vLLM or llama.cpp (`server`: when it changes, the model is checked again and the rest forgotten). Written by retriever; remove an entry to forget it |
| `mode` | `rounds` | `rounds` is the default (since 2026-12-18; set `plan` to go back). `plan`: the model plans, extracts and reviews. `framework` (experimental): one call classifies the question into a template (quantity, date, attribute, definition, comparison, cause, how-to, bridge), code searches for its slots, a small reader fills them, and one call writes; questions that fit no template are planned. See docs/history.md, "Experiment: framework mode". `rounds`: no planner, extraction or review call. Code searches the question and its keyword query, reads pages and picks passages; one call a round cites their numbered sentences (or copies quotes, with `round_citations` quote), writes or extends the answer, states what the question assumes and asks follow-up questions. Code keeps a fact only if the sentences it cites were shown (the quote is then the page's own sentences) or its quote is in the passage it names, checks the assumption against every passage shown (HHEM), and researches the follow-ups in the next round, up to `max_rounds` |
| `mock_llm` | `false` | Search only. Discovery and extraction run as in round 1 of rounds mode: code makes the queries (the question as written and its keyword query), searches, reads the pages and selects the passages. The model is never called, and no model server is looked for. The answer lists the passages found, best first, each with its source, and what was searched. For checking search and page reading on their own, at no model cost. Change it with `mock_llm on` in the console |
| `reader_model` | `onnx-community/roberta-base-squad2-ONNX` | Framework mode: the extractive reader (SQuAD 2.0, ONNX); downloads once. Empty: the model extracts instead |
| `reader_file` | `onnx/model_fp16.onnx` | The file in that repository (248 MB) |
| `reader_min_score` | 0 | How far a span must score above the reader's "no answer" to fill a slot |
| `prompt_cache` | `auto` | The system assumes you cache the prompt and schema wherever you host the model. Every call sends its fixed part first (the system prompt, then the schema) and the question's material after it, so a server with prefix caching reuses the fixed part. `auto`: servers known to take a cache hint get one: OpenAI `prompt_cache_key` (one key per schema), a llama.cpp found on this computer `cache_prompt`; no other server is sent a hint, so none can reject a field it does not know (many cache a repeated prefix on their own: DeepSeek, vLLM, Ollama). A server that rejects the hint gets none after that. Either way the cached input tokens the server reports are counted (`prompt_tokens_details.cached_tokens`; DeepSeek's `prompt_cache_hit_tokens`). `off`: send no hint |
| `llm_reasoning` | `auto` | `auto`: ask the server to skip hidden reasoning on mechanical steps (extraction, query rewriting, checks), which saves many tokens with "thinking" models. It tries `reasoning_effort: "none"` first, then `"low"` (gpt-oss accepts only low, medium or high), then nothing; each rejection happens once. gpt-oss (a model name holding "gpt-oss") reasons at "medium" by default on every call, so it is sent `reasoning_effort: "low"` on every call, light or not, until the server rejects it. `default`: never send reasoning settings |
| `llm_log_file` | empty | Write every model call to this JSONL file: prompt, reply, reasoning text, input, output and reasoning tokens, the reasoning effort sent, seconds and why the reply ended. See "What each step costs" below |
| `max_followups_per_round` | 3 | Rounds mode: follow-up questions one round may ask; plan mode: the reviewer may add per round |

### What each step costs

**The system assumes you cache the prompt and schema wherever you host the model.** Tokens used
(the total) therefore leave out the fixed system prompt and schema that every call sends again;
they are reported apart, never added in. What is counted is the question's own material: the
question, the answer so far, the passages and facts shown, and everything the model writes.

Input (prompt) and output tokens are counted apart everywhere, because output tokens cost more.
Hidden reasoning is output: it is counted inside the output tokens and also on its own.

Servers report only a call's whole input, so the fixed part's share of it is estimated: words
and runs of punctuation are counted in the fixed text and in the question's material, which
tokenizers split alike for prose and for JSON schemas. On the 58 round-1 prompts dumped on
2026-12-15, with the tokenizers of gpt-oss, Qwen 2.5, DeepSeek V3, Mistral Nemo and Llama 3.1, the
question's material came out 2.6% to 5.0% low on average (at worst 19.2% low). A server that turns
the schema into a grammar instead of reading it (llama.cpp in `json_schema` mode) sends fewer fixed
tokens than estimated. The budget (`max_run_tokens`) still counts every token the server counts,
the fixed part included, as a safety limit.

- The answer's footer says "tokens assume you cache the prompt and schema where you host the
  model: 3,400 used (2,500 input + 900 output, 600 of them reasoning); fixed prompt and schema,
  not in that total: 2,000 input (1,800 input read from the server's cache)". The part in
  brackets shows only when the server reports cached tokens.
- The JSON report has in `stats`: `prompt_tokens` (all the input the server counted),
  `instruction_tokens` (the fixed prompt and schema within it), `cached_tokens` (the input the
  server read from its cache), `completion_tokens` (output) and `reasoning_tokens`; the same per
  stage in `stats.stages`.
- The eval results have per question `tokens` (tokens used: input without the fixed part, plus
  output), `input_tokens` (without the fixed part), `output_tokens`, `reasoning_tokens`, and apart
  `instruction_tokens`, `server_input_tokens` (all input) and `cached_tokens`; the same per stage
  (`stage_tokens`, `stage_input_tokens`, `stage_cached_tokens`, ...), and their averages in the
  summary, whose first line states the caching assumption. `evals/compare_runs.py` compares
  tokens used; for results saved before this (no `instruction_tokens`), it takes their saved
  estimate of the fixed part out and says so.

For one call at a time, write the model-call log and summarise it per stage:

```bash
RETRIEVER_LLM_LOG_FILE=calls.jsonl retriever "Who was the 13th Deputy Speaker of the National Assembly of Pakistan?"
```

```bash
uv run python evals/summarize_llm_log.py calls.jsonl
```

The table has one row per stage (plan, extract, write, round, ...): calls, input, output, the
reasoning within the output, input and output per call, the fixed prompt and schema within the
input and the input read from the server's cache, replies cut off by the token limit, and
seconds. Its first line states the caching assumption and gives the tokens used. `--json` prints the same as JSON. The
log appends, so delete it between runs you want to compare.

Where the reasoning count comes from:

- the server's own count (`completion_tokens_details.reasoning_tokens`: OpenAI, Groq, vLLM)
  when it gives one;
- otherwise, when the reply carries its reasoning text (`reasoning_content`, `reasoning`, or a
  `<think>` block), its share of the output tokens, estimated by characters. The table says how
  many calls were estimated;
- a server that neither counts its reasoning nor returns it shows none, and the table says how
  many calls those were.

## Search

| Setting | Default | What it does |
|---|---|---|
| `search_providers` | `["brave","searxng","exa","tavily","jina","wikipedia"]` | The providers asked, all at once, each only if configured (a key, or for `searxng` a server: `searxng_url` or `searxng_local`); their results are fused by reciprocal rank. The menu's `search with` writes exactly the ticked ones. `ddgs` (free search) is deprecated: not listed by default, and left out by the menu; it still runs when listed here. |
| `search_fallback` | `["wikipedia"]` | Free providers asked when a search found nothing, or when every web search provider asked (`brave`, `searxng`, `exa`, `tavily`, `jina`, `ddgs`) found nothing or failed, whatever Wikipedia found (only `wikipedia` and `ddgs` are allowed here; a provider already asked is not asked again) (`ddgs`, deprecated, only when listed). |
| `web_scraping` | `auto` | Whether search may scrape search engines' public result pages: free search (`ddgs`) and a SearXNG server (a metasearch engine that scrapes from where it runs) do; the search APIs with a key (`brave`, `exa`, `tavily`, `jina`) and Wikipedia's API do not. `off`: no scraping at all; only the search APIs with a key and Wikipedia are asked, and `ddgs` is left out of `search_fallback` too (with no key set, only Wikipedia is searched, and the run and `retriever doctor` say so). `on`: free search and SearXNG are asked first, beside Wikipedia, and the search APIs with a key are kept as the fallback, asked only when the free ones found nothing or failed (when no scraping provider can run, the APIs are asked first). `auto`: the rule of `ddgs_primary` below, unchanged from before the switch. Change it with `scraping off` in the console or `retriever config set web_scraping off` |
| `paid_search` | `true` | Whether search may use the search APIs that take a key and charge for it (`brave`, `exa`, `tavily`, `jina`). `false`: none of them is asked, not even as the fallback, and the Jina Reader (the page-reading fallback) is used without your key, on its free and slower tier. Only free search (`ddgs`), a SearXNG server and Wikipedia search then; with `web_scraping` off as well, only Wikipedia, and the run and `retriever doctor` say so. The console's menu sets it from the ticks in search with: on with any of these APIs ticked, off with none. Or change it with `paid off` in the console or `retriever config set paid_search false` |
| `ddgs_primary` | `auto` | **Deprecated**, with `ddgs` (used only when `search_providers` lists `ddgs`). `auto`: free search runs beside the others only while fewer than 2 of `brave`, `searxng`, `exa`, `tavily` and `jina` are configured and working (a provider that fails twice in a row stops counting until it succeeds again), and otherwise waits for `search_fallback`. `always`: it runs on every search |
| `ddgs_backends` | `["yandex"]` | **Deprecated**, with `ddgs` (used only when `search_providers` lists `ddgs`). The engines free search (`ddgs`) asks: any of `brave`, `duckduckgo`, `bing`, `google`, `mojeek`, `yahoo`, `yandex`, `startpage`, `wikipedia`, `grokipedia`. Each engine is asked on its own, all at once, and their results are fused by reciprocal rank as providers' are; an engine that fails or is blocked (an HTTP status other than 200, or a robot check) does not stop the others, and one that failed twice in a row is left out for the rest of the run. `bing`, `google` and `yandex` are switched off inside ddgs and are called here directly. `["auto"]` lets ddgs pick (Wikipedia and Grokipedia first, then others, two at a time, until it has enough results). The default comes from a probe on 2026-12-17 from a cloud container (`evals/probe_ddgs_engines.py`, 10 SimpleQA questions per engine): only Yandex answered every search; Brave (429), DuckDuckGo (202), Google and Mojeek (403) and Yahoo (500) were blocked, and Bing answered for one word of each query. Engines blocked from a cloud address may answer from a home one: run the probe there and add the ones that answer. ddgs's own `wikipedia` engine is left out because the `wikipedia` provider covers it; Grokipedia's pages are in `skip_domains` |
| `wikipedia_language` | `en` | The Wikipedia edition the `wikipedia` provider searches |
| `wikimedia_contact` | (empty) | Your email or web address, put first in the User-Agent sent to Wikipedia and Wikidata: `retriever-bot/<version> (<contact>; https://github.com/Pranjal-IIT-Delhi/retriever) httpx/<version>`, the format of [Wikimedia's User-Agent policy](https://foundation.wikimedia.org/wiki/Policy:Wikimedia_Foundation_User-Agent_Policy). Wikimedia [rate-limits by tier](https://www.mediawiki.org/wiki/Wikimedia_APIs/Rate_limits): 10 API requests a minute for a client it cannot identify, 200 for a compliant User-Agent. The project's page is shared by everyone who runs retriever, so your own contact is what identifies you. `retriever setup` asks for it and `retriever doctor` warns when it is missing. Pages on Wikimedia sites are never read with the headless browser, which would ask under a browser's name |
| `wikimedia_concurrency` | `2` | Wikipedia and Wikidata API calls allowed in flight at once |
| `wikipedia_search_wait` | `0` | The longest pause (HTTP 429, Retry-After) Wikipedia's search may ask for that a search waits out. With 0 a search goes on with the other providers' results; before 2026-12-18 it waited up to 30 s, which made a no-model question take 20 to 35 s whenever Wikipedia asked for a pause |
| `brave_api_key` | empty | [Brave Search API](https://brave.com/search/api/) |
| `searxng_url` | empty | Your SearXNG instance; `json` must be listed under `search.formats` in its `settings.yml` |
| `searxng_local` | false | Run a SearXNG server on this computer, started with each session (in the background, so the first question does not wait) and stopped when retriever exits. `searxng_url`, when set, is used instead. Ticking it in the menu's `search with` asks to install it when it is not; yes installs it there and then: its newest source from GitHub and its own Python environment, with uv when there (about 120 MB), each step shown with its time. A search never installs it: with this on and SearXNG not installed, the searxng provider fails and says how to install it. An engine that blocks this computer's address blocks it through SearXNG too |
| `searxng_safesearch` | 1 | SearXNG's safe search: 0 off, 1 moderate, 2 strict |
| `keyword_query` | `scraping` | Round 1 also searches the question without its question words: `scraping`, on the free engines only (SearXNG, ddgs); `all`, the search APIs too; `off`, the question alone |
| `searxng_engines` | `["yandex", "duckduckgo"]` | The engines the local SearXNG asks: any of `yandex`, `duckduckgo`, `google`, `brave`, `qwant`. Yandex gets both of a question's searches (as written, and its keywords), at most 2 at once; every other engine gets the question as written, one search at a time, as they block a computer that asks often. On a home PC (2026-12-27) Yandex and DuckDuckGo gave the answer (DuckDuckGo until a CAPTCHA after several searches in a row), and Google, Brave and Qwant refused the first search. Not offered: Bing (its results were unrelated to the search), Mojeek and Startpage (switched off in SearXNG itself); any of these in a saved list is ignored. The menu's `searxng` row (just below `search with`, shown while SearXNG is ticked) ticks them. Each engine's searches, results and failures are in the run's report as `searxng/<engine>` |
| `engine_check` | `rest` | What happens when an engine of the local SearXNG refuses or asks for a human check (a CAPTCHA). `rest`: it is left alone for 3 minutes, or an hour after a CAPTCHA, also when retriever is closed and opened again. `solve`: a browser window opens and **you** solve the check, for `google` and `duckduckgo`; retriever never solves one. The engine is then searched in that same window for the rest of the session, one search at a time, as a site seldom asks again there. Google gives 3 results a search this way. Needs the browser add-on (`uv sync --inexact --extra browser`) and a browser: Brave if it is installed, and then no other; else playwright's Chromium, Chrome or Edge. The window has its own profile, not yours. Google's terms do not allow automated searches: keep it to light personal use. Also the menu's `human checks` row |
| `checks_per_run` | 2 | Most checks shown to you in one run, at least 2. A run is one question, or one whole question set. The strictest of the three limits wins; past it the engine rests |
| `checks_per_2_runs` | 2 | Most checks in 2 runs in a row, at least 2 |
| `checks_per_5_runs` | 3 | Most checks in 5 runs in a row, at least 3 |
| `check_wait` | 60 | Seconds a check waits for you (15 to 600). Then the engine rests for an hour and the search goes on without it |
| `searxng_dir` | empty | The local SearXNG's folder; empty: retriever's data folder (`RETRIEVER_DATA_DIR`, else `%LOCALAPPDATA%\retriever` on Windows, `~/Library/Application Support/retriever` on macOS, `~/.local/share/retriever` elsewhere), in `searxng`. Delete its `src` folder to get SearXNG's newest |
| `exa_api_key`, `tavily_api_key`, `jina_api_key` | empty | Other search APIs |
| `ddgs_retries` | 2 | Retries with backoff when free search is rate-limited (with `ddgs_backends` set to `["auto"]`; a listed engine that is refused is not retried, the others go on) |
| `ddgs_concurrency` | 2 | Free searches in flight at once, per engine (with `ddgs_backends` set to `["auto"]`, in all) |
| `search_results_per_query` | 6 | Results each search API (brave, exa, tavily, jina) is asked for per query, so a paid search costs the same. A query keeps up to `page_candidates` results merged from every provider, and the free scrapers (ddgs, searxng) are asked for that many, since they give links only and a walled page needs a next one; both paths then try the same number of pages |
| `search_timeout` | 15 | Seconds |
| `skip_domains` | video and social sites, grokipedia.com | Never read these sites |
| `unreliable_sources` | fan wikis and fan fiction, alternate-history forums, story subreddits, satire sites (`DEFAULT_UNRELIABLE_SOURCES` in `config.py`) | Never read as evidence. Each entry is a site with its subdomains (`fandom.com`) or a site and a path under it (`reddit.com/r/writingprompts`). Setting it replaces the list. Pages anywhere whose own schema.org metadata says they are satire or fiction (`SatiricalArticle`, or a `genre` such as satire, parody, fiction, fan fiction) are skipped too |

Free search (`ddgs`) and Wikipedia's own search (`wikipedia`) need no key and are always available (free search unless `web_scraping` is `off`). A provider that needs a key (`brave`, `exa`, `tavily`, `jina`) or a server (`searxng`) is asked only when it is set; without it, it is skipped with no warning.

## Your folders

Add files or folders with `retriever add` (or `add` in the console): with no path a picker opens and walks the whole computer, from the drives on Windows or `/` elsewhere. Up and Down move, Home, End and Page Up and Down jump, a letter jumps to the next name starting with it, Enter or Right opens a folder, Left or Backspace goes up one, Space ticks a file or folder (Enter ticks a file), and the first row then adds the ticked ones; Esc leaves, asking first if something is ticked. It lists only folders and files of a kind that is read; hidden ones are left out. Read: PDF, Word, Markdown, text, CSV and HTML; PowerPoint, Excel and EPUB with `uv sync --extra formats` (MarkItDown); pictures and scanned PDF pages with `uv sync --extra ocr` (RapidOCR). Nothing is copied or uploaded: the files stay where they are and their text goes into the index. The settings menu's "your files" row lists them, adds more (the picker) and removes one (Enter on it).

| Setting | Default | What it does |
|---|---|---|
| `folders` | `[]` | Files and folders searched before the web, as a JSON list; managed by `retriever add` and `retriever remove` |
| `sources` | `auto` | `auto`: your folders first, the web for what they do not answer; `local`: folders only; `web`: web only |
| `index_file` | next to the config file | Where the folder index (SQLite) is kept |
| `max_file_mb` | 50 | Larger files are not indexed |
| `local_max_pdf_pages` | 2000 | Pages read from each local PDF |
| `cross_check` | `false` | When your files answer, also search the web for the question as you typed it (nothing from the files is sent) and show where a file and a web page disagree: collapsed under the answer, both quotes side by side, each linked. The model names the pair; it is kept only when both quotes were found, one in a file and one on a web page. With `sources` `local`, web pages only check the files and are never used in the answer. The menu shows it as yes or no under `sources` while that is `auto` or `local` |
| `ocr` | `auto` | `auto`: scanned PDF pages (no text layer) and pictures (.png, .jpg, .tif, .bmp, .webp) in your files are read with RapidOCR when it is installed (`uv sync --extra ocr`, about 30 MB of models, on this computer); `off`: never. Web pages are never OCR'd |
| `file_privacy` | `off` | `off`: web searches go as the model wrote them, so a fact from your files can be looked up on the web (they may contain names or numbers from your files); `strict`: web searches never carry words the model saw in your files, unless you typed them (a search with too little left is not made) |
| `local_min_match` | 0.5 | Share of a search's words a file must contain to be read, so a file matching one common word costs no model call |
| `local_min_similarity` | 0.35 | Or: how close in meaning (cosine) one of its passages must be to the search. Tuned on the small test folder (right files 0.51 and up, web-only questions 0.18 and below); check it on your own folders |
| `embedding_model` | `minishlab/potion-base-8M` | Model2Vec model used to find files and passages by meaning ("span" for "wingspan", "automobile" for "car"); downloads once (about 30 MB). Empty: keywords only, which is also what happens when it cannot be downloaded |

## Reading pages

| Setting | Default | What it does |
|---|---|---|
| `fetch_concurrency` | 16 | Pages downloaded at once (it was 8; a sub-question now tries up to `page_candidates` at once) |
| `per_host_concurrency` | 2 | Pages downloaded at once from one site |
| `fetch_timeout` | 15 | Seconds per page |
| `extract_workers` | -1 | Worker processes that turn downloaded pages into text. Extraction holds Python's GIL, so pages extracted at once in threads slow each other down (8 large pages: 12.6 s in threads, 1.3 s in 4 processes). -1 means one fewer than the CPUs, at most 4; 0 extracts in this process, one page at a time. The CPUs counted are the logical ones this process may use (`os.process_cpu_count()` where Python has it), which can be more than the physical cores; each worker takes about 100 MB of memory (95 MB measured). The menu's `cores` row sets it |
| `max_page_bytes` | 8000000 | Larger pages are skipped |
| `max_pdf_pages` | 60 | PDF pages read |
| `min_document_chars` | 200 | Pages with less text are treated as failed |
| `page_candidates` | 12 | Search results a sub-question tries, best first and many at once. A page that is a bot wall, a copy of a page already read, too short or unreadable gives its slot to the next one. Reading stops when `pages_per_subquestion` good pages are in and every better-ranked result has finished |
| `page_budget_seconds` | 10 | Once this has passed and at least one good page is in, stop waiting for the rest. Every good page that arrived goes to passage selection |
| `page_rank_wait_seconds` | 2 | Once enough good pages are in, wait up to this long more for better-ranked pages already downloaded and being turned into text (large pages take 1-2 s), so a small low-ranked page that read faster does not take the best page's slot. Pages still downloading are not waited for. 0 turns the wait off |
| `page_fallbacks` | `["provider","doi","browser","reader"]` | Other routes to a page that refused, tried in this order, for the best-ranked `pages_per_subquestion` results only: `provider` the search provider's own copy of the page (Exa, Tavily), `doi` an open-access copy of a paper found through OpenAlex, `browser` headless Chromium (needs `browser_fallback`), `reader` the Jina Reader (needs `reader_fallback`), `archive` the Internet Archive's copy, cited at the archive's address (not in the default: it took up to 10 s a page and recovered 0 of 1,313 pages read in 189 questions). A route that does not apply to a page (no copy, no DOI) is not tried. Nothing is done to get past a wall itself |
| `blocked_site_limit` | 2 | After this many pages of one site were blocked in a run, its other pages are not downloaded, also those already waiting for a slot (the other routes are still tried) |
| `retry_failed_pages` | `true` | Rounds mode: a page that failed, was walled or read too short in an earlier round is read once more, every route in `page_fallbacks` allowed whatever its rank, when a later round's search returns it. Round 1 is unchanged |
| `provider_text` | `fallback` | Ask Exa and Tavily for the page text with each result, kept for the `provider` route; `off` asks for snippets only |
| `provider_text_chars` | 20000 | Most characters of page text asked for per result |
| `page_grid` | `on` | Live page cards on the web page and in the terminal: one card per result tried, with what became of it (reading, blocked, copy, used). `off` hides them |
| `browser_fallback` | `auto` | With the `browser` extra, render pages that need JavaScript in a browser with no window: Brave if it is installed, and then no other; else playwright's Chromium, Chrome or Edge. `off` to disable |
| `reader_fallback` | `jina` | Retry failed pages through the Jina Reader service, or `none` |
| `user_agent` | a desktop Chrome string | Sent with every request |

## Evidence and verification

| Setting | Default | What it does |
|---|---|---|
| `passage_words` | 120 | Words per passage |
| `bm25_candidates` | 30 | Passages kept by keyword ranking, and as many by meaning, fused before reranking. Keyword ranking indexes an ordinal's number too, in queries and passages alike ("13th" also as 13, "first" to "twentieth" as 1 to 20), and a lone digit is a word, so "the 13th Deputy Speaker" finds the row "\| 13 \| …" |
| `max_passages_per_source` | 3 | So one site cannot fill the evidence while other pages have passages to give. Slots still empty after this cap (few pages read, or near copies left out) go to the next best passages over it, never to a near copy |
| `rerank` | `onnx` | Re-score passage candidates with a cross-encoder. `onnx`: with `rerank_onnx_model` on onnxruntime, no PyTorch; `auto`: with sentence-transformers (`rerank_model`) when the `rerank` extra is installed, else not at all; `off` to disable |
| `rerank_model` | `cross-encoder/ms-marco-MiniLM-L-6-v2` | |
| `rerank_onnx_model` | `cross-encoder/ms-marco-MiniLM-L6-v2@233902d` (pinned) | The ONNX cross-encoder for `rerank=onnx` and `page_rerank`: a Hugging Face repository (`owner/name`, or `owner/name@commit` to pin it), a local folder or file. Until 2026-12-19 `jinaai/jina-reranker-v1-turbo-en` (file `onnx/model_int8.onnx`); see docs/history.md, 2026-12-19, for the measurements |
| `rerank_onnx_file` | `onnx/model_quint8_avx2.onnx` (`onnx/model_qint8_arm64.onnx` on ARM) | The ONNX file in that repository or folder (int8, 23 MB) |
| `rerank_candidates` | `0` | How many of the BM25 and meaning candidates the cross-encoder scores, best first; 0: all (up to 60, plus each page's best). The fused order puts every passage both rankers list first, so a cut hears only what both agree on: at 20, cmp-lfp-nmc's cycle counts (24th of 35) and its Wh/kg passage (in BM25's list only) were never scored. Pairs are scored one at a time, because the int8 model's score of a pair otherwise depends on the other pairs in its batch. On 2 cores all candidates take about 1.1 s a choice, against 0.5 s for the best 20 in batches of 16 |
| `early_rerank_per_page` | `4` | As each page arrives, while others are still being read, it is split into passages, every passage gets its similarity to the question, and the cross-encoder scores this many of its passages by meaning and as many by the page's own BM25 order. The pool-wide steps (BM25, the fused candidates, the cut, copies, the per-site cap) wait for the end, where a candidate not scored yet is scored. The passages chosen are the same as with `0` (all scoring at the end): on the SimpleQA and web30 fixtures, identical at 0, 2, 4, 6 and 8; at 4 the cross-encoder scores 4-5% more pairs in all and leaves about 40% of them for the end |
| `rerank_every_page` | `true` | Each page read also sends its best passage by BM25 and by meaning to the cross-encoder when neither top list holds it, so no page goes unheard because others filled both lists |
| `rerank_earlier_pages` | `true` | Rounds mode: a follow-up round chooses its passages from the pages earlier rounds read as well as its own, ranked against the follow-up question; passages already shown are left out. Round 1 is unchanged |
| `rerank_onnx_tokenizer` | empty | Where its `tokenizer.json` is; empty: beside the model |
| `table_sections` | `true` | Every table, small or large, is passages of its own, never merged with the prose around it. Its header (the header row, its `|---|` line and any one-cell title row above) and the short heading line above the table are taken off; its other rows go in sections of whole rows, one row shared between neighbours, sized so the heading, the header and the rows fit in what the cross-encoder reads: 512 tokens less 128 for the query, counted in the cross-encoder's own tokenizer (an estimate when it does not rerank). Each section shows the header above its rows, to the cross-encoder and to the model; the header is not quotable. A header over half the room is cut to that half; a row longer than the room is a section of its own. A page that holds a table is never kept whole by `whole_page_words`. false: tables are split like prose (replaces `table_passage_words`, 2026-12-17: 400 words of table ran to 800 or more tokens, and the cross-encoder never read the rows past 512) |
| `table_section_titles` | `true` | The cross-encoder reads a table section with its page's title in front, and sections are sized with the title counted; table rows rarely name their subject (2026-12-17, simpleqa-4223: the Codd award table's section with "1995 \| David DeWitt" scored -1.67 without the title, 2.50 with it). BM25, the meaning ranker and the model's view are unchanged. Only with `table_sections` on |
| `whole_page_words` | 400 | A page of at most this many words is one passage, unless it holds a table (with `table_sections` on). 0: off |
| `rerank_query` | `question` | What the cross-encoder scores pages and passages against: `question`, the sub-question alone; `joined`, the sub-question and its search queries together (the default until 2026-12-19: cross-encoders are trained on one short query). BM25 and meaning ranking use them all either way |
| `passage_titles` | `true` | The cross-encoder reads every prose passage with its page's title and the section heading it sits under in front ("He received the award in 1995" names nobody). BM25, meaning and the model's view are unchanged |
| `heading_splits` | `false` | A section heading starts a new passage. Measured 2026-12-19: fewer answers in passage 1 on web pages, so off |
| `reference_lists` | `below3` | Passages that are reference or external-link lists (at least half their lines citations): `below3`, chosen as ranked but never shown in the first 3 places (a reordering of the passages chosen, so no answer is lost); `drop`, never shown unless nothing else is left; `keep`, as ranked |
| `second_rerank` | `off` | `onnx`: a second, larger cross-encoder (`second_rerank_onnx_model`, gte-reranker-modernbert-base int8, 151 MB, pinned) re-orders the first one's best `second_rerank_top` (12) passages. About +0.75 s a question on 4 cores and no significant gain on 2026-12-19, so off |
| `table_headers` | `true` | A passage that starts inside a list (or a table, with `table_sections` off) carries the heading above it and the table's header row (the first row with two or more cells filled, so a one-cell title row above the header is shown as the table's title), for ranking and in the extractor's view (never as quotable text) |
| `page_rerank` | `onnx` | Order the merged search results by the ONNX cross-encoder before taking `pages_per_subquestion` of them. `onnx`: the model's order; `fuse`: the model's order fused with the search order |
| `page_rerank_candidates` | 20 | How many merged search results the page reranker scores |
| `round_citations` | `sentence` | Rounds mode. `sentence`: each passage's sentences are numbered ({1}, {2}, ...) and a fact cites 1 to 3 of them (P2.3); code makes the quote from the page's own sentences, so the reply spends fewer output tokens (the numbers add about 255 input tokens a question on the saved round-1 prompts, gpt-oss tokenizer). `quote`: the model copies 6 to 40 words and code finds them in the passage. `evals/citation_bench.py` compares the two on your model |
| `extraction_citations` | `quote` | `quote`: the model copies the exact words, and code finds them on the page. `sentence`: the model cites numbered sentences and code builds the quote, which spends fewer output tokens; pair it with a support check, since the copying step no longer forces the model to read closely |
| `quote_match_threshold` | 90 | How closely a quote must match the page (50-100) |
| `min_quote_words` | 4 | Shorter quotes are rejected |
| `support_check` | `auto` | Checks each extracted claim against its quote: `minicheck`, `llm`, `off`, or `auto` (MiniCheck if the `verify` extra is installed, else off). Whatever the setting, a claim with a number that is not in its quote is dropped |
| `answer_check` | `hhem` | Checks each statement of the written answer against the quotes it cites, without a model call. The gate is the quote check, always on: a statement is kept only when every quote it cites appears in the passage it came from (whitespace, quote marks and layout markers such as table bars and Markdown emphasis normalised, nothing else); a quote not found is the only reason a citation fails, besides a failed calculation. `hhem` then marks, and never removes: HHEM-2.1-Open, a small local model (220 MB, ONNX), scores each kept statement against the user's question, its cited quotes and the statement before it; at or above `hhem_threshold` it is marked as sourced (`support: source`), below it as the agent's claim (`support: agent_claim`, with its score), shown so in the answer, and kept with its citation. A low score starts no new search, reading or round. `off`: the quote check only, and statements are marked `not_checked`. MiniCheck was measured for this and removed (see docs/history.md). A statement that copies a quote word for word skips the check; a calculated number is checked by code, and the result and its "(calculated: ...)" note are taken out before the model sees the statement (a sentence whose main clause is the calculation, such as "The wingspan is 10.5 feet", is checked by code alone; so is a number the writer typed out when it is exactly the number code computed). A quote from table rows is read by HHEM as a sentence of its cells named by the header row, with the table's heading in front ("Order: 13; Deputy Speaker: Mohammad Nawaz Khokhar; Time Duration: …"); the reader still sees the row as the page has it, and quote matching ignores the `\|` between cells. If HHEM cannot run, the statements are marked "not checked"; there is no fallback to the language model. `off` |
| `hhem_model` | `pranjal278/hhem-2.1-open-onnx@04e4b5f7…` | Where HHEM-2.1-Open (ONNX) comes from: a Hugging Face repository (`owner/name`, or `owner/name@commit` to pin one revision), a local folder or a local `.onnx` file. The default is the [hosted export](https://huggingface.co/pranjal278/hhem-2.1-open-onnx), pinned to the revision that was checked. Empty: the answer check cannot run and answers are shown as not checked |
| `hhem_file` | `hhem-2.1-open-fp16.onnx` | The ONNX file in that repository or folder |
| `hhem_tokenizer` | `google/flan-t5-base@7bcac572…` | The FLAN-T5-base tokenizer HHEM uses: a Hugging Face repository (pinned as for `hhem_model`), a folder or a `tokenizer.json` |
| `hhem_threshold` | `0.5` | A statement HHEM scores below this is kept and shown as the agent's claim, not a sourced fact (it was removed until 2026-12-15). The question's assumption (`assumption_check`) still counts a quote as supporting it only at or above this. 0.5 is HHEM's own default; a threshold fitted on RAGTruth's training answers (0.65) flagged more supported statements, so 0.5 stays |
| `subject_check` | `wikidata` | Looks the question's subject (as the planner copied it from the question) up in Wikidata, by exact name or alias. When it is not there, the answer starts with a fixed sentence: "No verified information about “zorbium” was found. Assumption: you may have meant zirconium." What was assumed comes from the search engine's spelling correction, the planner's other name (only if that one is in Wikidata) or the Wikipedia page behind the answer. At a terminal, retriever asks "Did you mean zirconium?" before researching instead. A failed lookup (no network, rate limit) adds no sentence; the run's stats say "not checked". A subject that is not in Wikidata as written but has a run of two or more of its words at its start or end that is ("13th Deputy Speaker of the National Assembly of Pakistan" around "National Assembly of Pakistan") is a description, not a name: no sentence is added, and whether it exists is the assumption check's job (at most 6 such runs are looked up, longest first). Not done when your folders are searched, whose subjects are rarely in Wikidata. `off` |
| `assumption_check` | `hhem` | When the planner finds the question takes something unusual for granted ("A human has walked on Mars."), that is researched first and HHEM judges it against each quote found (a table row as a sentence with its column names, as in `answer_check`). The question itself is researched either way, and if the assumption is not confirmed yet, HHEM judges it again against every quote the research verified (a question's own pages often confirm it). Without `assumption_sources` independent sites supporting it then, the question is not answered and a fixed sentence says why. If HHEM cannot run, the question is answered with a sentence saying the assumption could not be checked. `off` |
| `assumption_sources` | 2 | Independent sites needed to confirm an assumption (1-5). Subdomains count as one site (en. and de.wikipedia.org), and so do two sites whose long quotes are near copies |
| `single_source` | `note` | When the direct answer rests on one web site only, it starts "Only one source says this (site):". Not when it cites your own files. Before counting, a verified quote from another site that the answer cites elsewhere is scored by HHEM against the direct answer; one that supports it is added to its citations (needs `answer_check` `hhem`). `off` |
| `minicheck_model` | `flan-t5-large` | |
| `support_threshold` | 0.5 | Minimum support score |

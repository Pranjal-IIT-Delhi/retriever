# Round 1 inputs: summary

| id | category | input tokens | pages read | pages tried | passages | search calls | by provider | errors | seconds |
|---|---|---|---|---|---|---|---|---|---|
| gen-001 | long_tail | 2489 | 9 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 12.0 |
| gen-004 | near_miss | 2534 | 7 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 10.1 |
| gen-005 | false_premise | 2455 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 10.1 |
| gen-006 | explain | 2249 | 9 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 8.0 |
| gen-007 | unanswerable | 2370 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 15.4 |
| gen-008 | document | 2214 | 5 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 16.5 |
| gen-009 | comparison | 2682 | 6 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 8.9 |
| gen-013 | table | 2847 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 6.8 |
| gen-014 | recent | 2380 | 6 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 5.0 |
| gen-020 | multi_hop | 2500 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 8.0 |

Questions: 10; with a round 1 prompt: 10; with errors or warnings: 0.
Input tokens: min 2214, median 2472, max 2847 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)).
Search calls a question: min 8, median 8, max 8.
Wikimedia HTTP 429 (waited out, then sent again): 0 in 0 of 10 questions.

| category | questions | min | median | max |
|---|---|---|---|---|
| comparison | 1 | 2682 | 2682 | 2682 |
| document | 1 | 2214 | 2214 | 2214 |
| explain | 1 | 2249 | 2249 | 2249 |
| false_premise | 1 | 2455 | 2455 | 2455 |
| long_tail | 1 | 2489 | 2489 | 2489 |
| multi_hop | 1 | 2500 | 2500 | 2500 |
| near_miss | 1 | 2534 | 2534 | 2534 |
| recent | 1 | 2380 | 2380 | 2380 |
| table | 1 | 2847 | 2847 | 2847 |
| unanswerable | 1 | 2370 | 2370 | 2370 |

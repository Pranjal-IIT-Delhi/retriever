# Round 1 inputs: summary

| id | category | input tokens | pages read | pages tried | passages | search calls | by provider | errors | seconds |
|---|---|---|---|---|---|---|---|---|---|
| gen-001 | long_tail | 2491 | 6 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 1 | 8.1 |
| gen-004 | near_miss | 2581 | 4 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 8.0 |
| gen-005 | false_premise | 2355 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 35.6 |
| gen-006 | explain | 2274 | 6 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 28.0 |
| gen-007 | unanswerable | 2537 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 12.4 |
| gen-008 | document | 2385 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 1 | 6.9 |
| gen-009 | comparison | 2622 | 5 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 33.4 |
| gen-013 | table | 3130 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 33.8 |
| gen-014 | recent | 2582 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 6.1 |
| gen-020 | multi_hop | 2892 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 1 | 5.4 |

Questions: 10; with a round 1 prompt: 10; with errors or warnings: 5.
Input tokens: min 2274, median 2559, max 3130 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)).
Search calls a question: min 8, median 8, max 8.

| category | questions | min | median | max |
|---|---|---|---|---|
| comparison | 1 | 2622 | 2622 | 2622 |
| document | 1 | 2385 | 2385 | 2385 |
| explain | 1 | 2274 | 2274 | 2274 |
| false_premise | 1 | 2355 | 2355 | 2355 |
| long_tail | 1 | 2491 | 2491 | 2491 |
| multi_hop | 1 | 2892 | 2892 | 2892 |
| near_miss | 1 | 2581 | 2581 | 2581 |
| recent | 1 | 2582 | 2582 | 2582 |
| table | 1 | 3130 | 3130 | 3130 |
| unanswerable | 1 | 2537 | 2537 | 2537 |

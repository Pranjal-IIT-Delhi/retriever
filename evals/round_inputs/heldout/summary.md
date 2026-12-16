# Round 1 inputs: summary

| id | category | input tokens | pages read | pages tried | passages | search calls | by provider | errors | seconds |
|---|---|---|---|---|---|---|---|---|---|
| gen-001 | long_tail | 2251 | 5 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 16.3 |
| gen-004 | near_miss | 2361 | 5 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 15.6 |
| gen-005 | false_premise | 2533 | 6 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 4 | 4.2 |
| gen-006 | explain | 2290 | 6 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 4 | 3.2 |
| gen-007 | unanswerable | 2518 | 9 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 4 | 6.2 |
| gen-008 | document | 2465 | 7 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 4 | 6.1 |
| gen-009 | comparison | 2674 | 8 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 4 | 7.3 |
| gen-013 | table | 2812 | 8 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 4 | 7.8 |
| gen-014 | recent | 2497 | 8 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 3 | 4.7 |
| gen-020 | multi_hop | 2918 | 7 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 4 | 4.8 |

Questions: 10; with a round 1 prompt: 10; with errors or warnings: 10.
Input tokens: min 2251, median 2507.5, max 2918 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)).
Search calls a question: min 8, median 8, max 8.

| category | questions | min | median | max |
|---|---|---|---|---|
| comparison | 1 | 2674 | 2674 | 2674 |
| document | 1 | 2465 | 2465 | 2465 |
| explain | 1 | 2290 | 2290 | 2290 |
| false_premise | 1 | 2533 | 2533 | 2533 |
| long_tail | 1 | 2251 | 2251 | 2251 |
| multi_hop | 1 | 2918 | 2918 | 2918 |
| near_miss | 1 | 2361 | 2361 | 2361 |
| recent | 1 | 2497 | 2497 | 2497 |
| table | 1 | 2812 | 2812 | 2812 |
| unanswerable | 1 | 2518 | 2518 | 2518 |

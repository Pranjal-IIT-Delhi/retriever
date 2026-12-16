# Round 1 inputs: summary

| id | category | input tokens | pages read | pages tried | passages | search calls | by provider | errors | seconds |
|---|---|---|---|---|---|---|---|---|---|
| gen-001 | long_tail | 2887 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 9.9 |
| gen-004 | near_miss | 2420 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 7.2 |
| gen-005 | false_premise | 2353 | 6 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 9.1 |
| gen-006 | explain | 2851 | 9 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 9.0 |
| gen-007 | unanswerable | 2447 | 7 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 17.5 |
| gen-008 | document | 2319 | 5 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 15.5 |
| gen-009 | comparison | 3058 | 5 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 10.2 |
| gen-013 | table | 2660 | 5 | 6 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 16.4 |
| gen-014 | recent | 2754 | 7 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 9.3 |
| gen-020 | multi_hop | 2789 | 6 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 8.5 |

Questions: 10; with a round 1 prompt: 10; with errors or warnings: 10.
Input tokens: min 2319, median 2707, max 3058 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)).
Search calls a question: min 8, median 8, max 8.
Wikimedia HTTP 429 (waited out, then sent again): 0 in 0 of 10 questions.

| category | questions | min | median | max |
|---|---|---|---|---|
| comparison | 1 | 3058 | 3058 | 3058 |
| document | 1 | 2319 | 2319 | 2319 |
| explain | 1 | 2851 | 2851 | 2851 |
| false_premise | 1 | 2353 | 2353 | 2353 |
| long_tail | 1 | 2887 | 2887 | 2887 |
| multi_hop | 1 | 2789 | 2789 | 2789 |
| near_miss | 1 | 2420 | 2420 | 2420 |
| recent | 1 | 2754 | 2754 | 2754 |
| table | 1 | 2660 | 2660 | 2660 |
| unanswerable | 1 | 2447 | 2447 | 2447 |

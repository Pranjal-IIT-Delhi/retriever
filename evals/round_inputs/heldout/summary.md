# Round 1 inputs: summary

The system assumes you cache the prompt and schema where you host the model: tokens are the question's material; the fixed system prompt and schema are shown apart, never added in.

| id | category | question tokens | pages read | pages tried | passages | search calls | by provider | errors | seconds |
|---|---|---|---|---|---|---|---|---|---|
| gen-001 | long_tail | 2634 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 19.7 |
| gen-004 | near_miss | 2029 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 10.6 |
| gen-005 | false_premise | 2098 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 11.1 |
| gen-006 | explain | 2108 | 9 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 9.9 |
| gen-007 | unanswerable | 1885 | 5 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 16.1 |
| gen-008 | document | 1660 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 17.7 |
| gen-009 | comparison | 2106 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 13.2 |
| gen-013 | table | 2310 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 8.1 |
| gen-014 | recent | 1789 | 7 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 8.5 |
| gen-020 | multi_hop | 2619 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 11.5 |

Questions: 10; with a round 1 prompt: 10; with errors or warnings: 0.
Question tokens: min 1660, median 2102, max 2634; under 2,000: 3 of 10 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)). Fixed apart, not in those counts: system prompt 552 + schema 1782.
Search calls a question: min 8, median 8, max 8.
Wikimedia HTTP 429 (waited out, then sent again): 0 in 0 of 10 questions.

| category | questions | min | median | max |
|---|---|---|---|---|
| comparison | 1 | 2106 | 2106 | 2106 |
| document | 1 | 1660 | 1660 | 1660 |
| explain | 1 | 2108 | 2108 | 2108 |
| false_premise | 1 | 2098 | 2098 | 2098 |
| long_tail | 1 | 2634 | 2634 | 2634 |
| multi_hop | 1 | 2619 | 2619 | 2619 |
| near_miss | 1 | 2029 | 2029 | 2029 |
| recent | 1 | 1789 | 1789 | 1789 |
| table | 1 | 2310 | 2310 | 2310 |
| unanswerable | 1 | 1885 | 1885 | 1885 |

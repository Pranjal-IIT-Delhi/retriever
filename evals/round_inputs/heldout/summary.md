# Round 1 inputs: summary

The system assumes you cache the prompt and schema where you host the model: tokens are the question's material; the fixed system prompt and schema are shown apart, never added in.

| id | category | question tokens | pages read | pages tried | passages | search calls | by provider | errors | seconds |
|---|---|---|---|---|---|---|---|---|---|
| gen-001 | long_tail | 2199 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 18.1 |
| gen-004 | near_miss | 2794 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 12.0 |
| gen-005 | false_premise | 1521 | 8 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 8.3 |
| gen-006 | explain | 1989 | 7 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 10.0 |
| gen-007 | unanswerable | 1816 | 7 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 17.8 |
| gen-008 | document | 1669 | 6 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 16.4 |
| gen-009 | comparison | 1867 | 5 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 11.9 |
| gen-013 | table | 1744 | 8 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 9.4 |
| gen-014 | recent | 1795 | 6 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 16.2 |
| gen-020 | multi_hop | 2455 | 8 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 9.6 |

Questions: 10; with a round 1 prompt: 10; with errors or warnings: 0.
Question tokens: min 1521, median 1841.5, max 2794; under 2,000: 7 of 10 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)). Fixed apart, not in those counts: system prompt 552 + schema 1782.
Search calls a question: min 8, median 8, max 8.
Wikimedia HTTP 429 (waited out, then sent again): 0 in 0 of 10 questions.

| category | questions | min | median | max |
|---|---|---|---|---|
| comparison | 1 | 1867 | 1867 | 1867 |
| document | 1 | 1669 | 1669 | 1669 |
| explain | 1 | 1989 | 1989 | 1989 |
| false_premise | 1 | 1521 | 1521 | 1521 |
| long_tail | 1 | 2199 | 2199 | 2199 |
| multi_hop | 1 | 2455 | 2455 | 2455 |
| near_miss | 1 | 2794 | 2794 | 2794 |
| recent | 1 | 1795 | 1795 | 1795 |
| table | 1 | 1744 | 1744 | 1744 |
| unanswerable | 1 | 1816 | 1816 | 1816 |

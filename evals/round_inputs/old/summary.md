# Round 1 inputs: summary

The system assumes you cache the prompt and schema where you host the model: tokens are the question's material; the fixed system prompt and schema are shown apart, never added in.

| id | category | question tokens | pages read | pages tried | passages | search calls | by provider | errors | seconds |
|---|---|---|---|---|---|---|---|---|---|
| cmp-http3 | compare | 2248 | 7 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 8.7 |
| cmp-lfp-nmc | compare | 1758 | 7 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 13.0 |
| cmp-python-go | compare | 1617 | 10 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 17.0 |
| cmp-sqlite-pg | compare | 1580 | 6 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 10.2 |
| cmp-tcp-udp | compare | 1374 | 7 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 17.8 |
| exp-bloom | explain | 1528 | 9 | 11 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 15.2 |
| exp-crispr | explain | 1454 | 9 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 10.0 |
| exp-mrna | explain | 1538 | 6 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 8.6 |
| exp-seasons | explain | 1390 | 6 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 7.6 |
| exp-sky | explain | 1477 | 9 | 11 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 10.0 |
| fact-apollo | fact | 1522 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 19.0 |
| fact-austen | fact | 1840 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 7.6 |
| fact-boiling | fact | 1665 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 6.4 |
| fact-bones | fact | 1955 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 8.6 |
| fact-brazil | fact | 1548 | 7 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 11.5 |
| fact-c14 | fact | 1805 | 7 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 7.7 |
| fact-canberra | fact | 2230 | 7 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 14.1 |
| fact-challenger | fact | 2038 | 6 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 11.5 |
| fact-eiffel | fact | 1668 | 5 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 8.7 |
| fact-everest | fact | 1563 | 7 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 10.8 |
| fact-jupiter | fact | 1570 | 7 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 8.1 |
| fact-kilimanjaro | fact | 1944 | 6 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 8.8 |
| fact-light | fact | 1514 | 7 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 14.7 |
| fact-python | fact | 1873 | 9 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 7.8 |
| fact-www | fact | 1963 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 9.3 |
| how-compound | howto | 1529 | 10 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 11.7 |
| how-git-undo | howto | 1499 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 16.2 |
| how-venv | howto | 1585 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 13.0 |
| simpleqa-168 | simpleqa | 1860 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 17.4 |
| simpleqa-1715 | simpleqa | 1845 | 6 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 1 | 11.8 |
| simpleqa-1721 | simpleqa | 1580 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 17.5 |
| simpleqa-2324 | simpleqa | 1520 | 6 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 17.5 |
| simpleqa-2343 | simpleqa | 2192 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 6.6 |
| simpleqa-2596 | simpleqa | 1629 | 7 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 10.7 |
| simpleqa-2820 | simpleqa | 1559 | 5 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 5.9 |
| simpleqa-2876 | simpleqa | 1738 | 7 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 14.7 |
| simpleqa-2904 | simpleqa | 3020 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 17.5 |
| simpleqa-295 | simpleqa | 1648 | 8 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 16.7 |
| simpleqa-3793 | simpleqa | 2587 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 8.2 |
| simpleqa-3849 | simpleqa | 2055 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 10.7 |
| simpleqa-411 | simpleqa | 2069 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 10.1 |
| simpleqa-4223 | simpleqa | 2811 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 9.1 |
| simpleqa-4300 | simpleqa | 2798 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 9.6 |
| simpleqa-464 | simpleqa | 1857 | 7 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 10.4 |
| simpleqa-72 | simpleqa | 2566 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 19.4 |
| simpleqa-841 | simpleqa | 2093 | 7 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 10.8 |
| simpleqa-941 | simpleqa | 2019 | 7 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 15.0 |
| simpleqa-980 | simpleqa | 1700 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 18.0 |

Questions: 48; with a round 1 prompt: 48; with errors or warnings: 1.
Question tokens: min 1374, median 1719, max 3020; under 2,000: 35 of 48 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)). Fixed apart, not in those counts: system prompt 552 + schema 1782.
Search calls a question: min 8, median 8, max 8.
Wikimedia HTTP 429 (waited out, then sent again): 0 in 0 of 48 questions.

| category | questions | min | median | max |
|---|---|---|---|---|
| compare | 5 | 1374 | 1617 | 2248 |
| explain | 5 | 1390 | 1477 | 1538 |
| fact | 15 | 1514 | 1805 | 2230 |
| howto | 3 | 1499 | 1529 | 1585 |
| simpleqa | 20 | 1520 | 1939.5 | 3020 |

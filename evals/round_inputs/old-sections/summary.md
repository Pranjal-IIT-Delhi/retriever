# Round 1 inputs: summary

The system assumes you cache the prompt and schema where you host the model: tokens are the question's material; the fixed system prompt and schema are shown apart, never added in.

| id | category | question tokens | pages read | pages tried | passages | search calls | by provider | errors | seconds |
|---|---|---|---|---|---|---|---|---|---|
| cmp-http3 | compare | 1803 | 7 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 17.7 |
| cmp-lfp-nmc | compare | 1517 | 8 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 22.0 |
| cmp-python-go | compare | 1565 | 8 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 26.6 |
| cmp-sqlite-pg | compare | 1627 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 24.4 |
| cmp-tcp-udp | compare | 1455 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 30.6 |
| exp-bloom | explain | 1410 | 6 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 30.9 |
| exp-crispr | explain | 1584 | 7 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 15.9 |
| exp-mrna | explain | 1678 | 5 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 23.6 |
| exp-seasons | explain | 1530 | 6 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 23.7 |
| exp-sky | explain | 1017 | 8 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 16.0 |
| fact-apollo | fact | 1400 | 7 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 31.9 |
| fact-austen | fact | 1755 | 5 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 22.2 |
| fact-boiling | fact | 1620 | 8 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 26.7 |
| fact-bones | fact | 1670 | 5 | 6 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 14.7 |
| fact-brazil | fact | 1537 | 6 | 6 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 28.9 |
| fact-c14 | fact | 2083 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 25.5 |
| fact-canberra | fact | 1438 | 6 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 23.0 |
| fact-challenger | fact | 2255 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 21.8 |
| fact-eiffel | fact | 1756 | 8 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 27.7 |
| fact-everest | fact | 1500 | 6 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 30.9 |
| fact-jupiter | fact | 1809 | 5 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 17.8 |
| fact-kilimanjaro | fact | 1944 | 7 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 27.0 |
| fact-light | fact | 1497 | 8 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 19.0 |
| fact-python | fact | 1788 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 24.3 |
| fact-www | fact | 1621 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 24.1 |
| how-compound | howto | 1558 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 22.5 |
| how-git-undo | howto | 1707 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 31.0 |
| how-venv | howto | 1542 | 7 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 23.6 |
| simpleqa-168 | simpleqa | 1707 | 7 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 28.0 |
| simpleqa-1715 | simpleqa | 1752 | 5 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 24.3 |
| simpleqa-1721 | simpleqa | 1720 | 8 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 27.9 |
| simpleqa-2324 | simpleqa | 1429 | 6 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 18.1 |
| simpleqa-2343 | simpleqa | 1555 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 17.7 |
| simpleqa-2596 | simpleqa | 1617 | 9 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 27.0 |
| simpleqa-2820 | simpleqa | 1468 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 23.2 |
| simpleqa-2876 | simpleqa | 1826 | 6 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 21.1 |
| simpleqa-2904 | simpleqa | 2852 | 6 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 33.7 |
| simpleqa-295 | simpleqa | 1479 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 25.6 |
| simpleqa-3793 | simpleqa | 2213 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 26.7 |
| simpleqa-3849 | simpleqa | 2148 | 7 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 27.9 |
| simpleqa-411 | simpleqa | 2092 | 5 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 25.3 |
| simpleqa-4223 | simpleqa | 1764 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 13.2 |
| simpleqa-4300 | simpleqa | 1761 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 15.9 |
| simpleqa-464 | simpleqa | 2077 | 9 | 12 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 25.0 |
| simpleqa-72 | simpleqa | 2045 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 25.9 |
| simpleqa-841 | simpleqa | 1998 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 19.7 |
| simpleqa-941 | simpleqa | 1709 | 8 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 23.9 |
| simpleqa-980 | simpleqa | 1577 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 20.5 |

Questions: 48; with a round 1 prompt: 48; with errors or warnings: 22.
Question tokens: min 1017, median 1674, max 2852; under 2,000: 40 of 48 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)). Fixed apart, not in those counts: system prompt 552 + schema 1782.
Search calls a question: min 8, median 8, max 8.
Wikimedia HTTP 429 (waited out, then sent again): 0 in 0 of 48 questions.

| category | questions | min | median | max |
|---|---|---|---|---|
| compare | 5 | 1455 | 1565 | 1803 |
| explain | 5 | 1017 | 1530 | 1678 |
| fact | 15 | 1400 | 1670 | 2255 |
| howto | 3 | 1542 | 1558 | 1707 |
| simpleqa | 20 | 1429 | 1756.5 | 2852 |

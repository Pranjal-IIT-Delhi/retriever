# Where the SimpleQA answers were lost (2026-12-13 baseline)

Made by `evals/trace_losses.py` from `simpleqa.json` and `simpleqa.llm.jsonl.gz` (no model run, no network):

```bash
uv run python evals/trace_losses.py evals/baseline/2026-12-13/simpleqa.json evals/baseline/2026-12-13/simpleqa.llm.jsonl.gz --questions evals/simpleqa_sample.jsonl
```

| Question | search | passages | extracted | verified | answer | Last stage with it |
|---|---|---|---|---|---|---|
| simpleqa-2324 | exact | partial | - | - | - | search |
| simpleqa-2904 | - | - | - | - | - | none |
| simpleqa-1715 | - | - | - | - | - | none |
| simpleqa-2596 | - | - | - | - | - | none |
| simpleqa-411 | exact | exact | exact | exact | - | verified |
| simpleqa-841 | exact | - | - | - | - | search |
| simpleqa-1721 | - | exact | exact | exact | - | verified |

## Causes (read from the log and the saved answers)

| Question | Lost at | What happened |
|---|---|---|
| simpleqa-841 | search | The quick search for the question as written found the answer; the planner's three rewritten queries found no page, so nothing was read. |
| simpleqa-2324 | search | The quick search snippets held the full date (Wikipedia and three wikis); those pages were not read. The pages read gave "Oct. 30" without the year, which the extractor skipped. |
| simpleqa-2596 | search | Every search returned nothing: 0 pages read, and no quick search results. |
| simpleqa-1715 | search | Every search returned nothing: 0 pages read, and no quick search results. |
| simpleqa-2904 | passages | The parliament's numbered list of deputy speakers was read, but the passage sent to the extractor stopped at row 7. Whether row 13 was on the page read needs the fixtures (step 2). The rows kept their numbers. |
| simpleqa-411 | answer | "Jesus" was in the verified facts; the writer said the garment belongs to the angel. |
| simpleqa-1721 | grading | The answer ("dismissed for her rough singing style") means the expected one ("she was considered too rough"); a person decides such cases. |

## Each question

- **simpleqa-2324**: What day, month, and year did Disney Entertainment Projects open DisneyFest in Singapore?
  - expected: October 30, 1997; 30 October 1997; answered: DisneyFest opened in Singapore during the 1997-98 holiday season, specifically kicking off the year-end holiday season.
  - planner query: When was DisneyFest first held in Singapore by Disney Entertainment Projects?
  - planner query: What is the opening date of DisneyFest in Singapore according to official Disney records?
  - planner query: Did Disney Entertainment Projects launch DisneyFest in Singapore on October 30, 1997?
- **simpleqa-2904**: What were the first, middle, and last names of the 13th Deputy Speaker of the National Assembly of Pakistan?
  - expected: Mohammad Nawaz Khokhar; answered: The 13th Deputy Speaker is Ghulam Mustafa Shah.
  - planner query: Who was the deputy speaker of the National Assembly of Pakistan during the 13th Parliament?
  - planner query: What are the first, middle, and last names of the 13th Deputy Speaker of Pakistan's National Assembly?
  - planner query: List of deputy speakers of the National Assembly of Pakistan including the 13th term
- **simpleqa-1715**: What's the caption of Figure 5 of the paper "Semantic Maps of Causation: New Hybrid Approaches Based on Corpora and Grammar Descriptions" by Levshina 2022?
  - expected: A MDS solution Top: dimensions 1 and 2; bottom: dimensions 1 and 3; answered: No verified answer.
  - the quick search returned no results
  - planner query: what is the caption of figure 5 in the paper semantic maps of causation new hybrid approaches based on corpora and grammar descriptions by levshina 2022
- **simpleqa-2596**: What day, month, and year did the singer and actress Vanessa Hudgens marry Cole Tucker?
  - expected: 2 December 2023; December 2, 2023; answered: No verified answer.
  - the quick search returned no results
  - planner query: When did Vanessa Hudgens get married to Cole Tucker?
  - planner query: What is the wedding date of Vanessa Hudgens and Cole Tucker?
  - planner query: Did Vanessa Hudgens marry Cole Tucker and if so when?
- **simpleqa-411**: To whom does the garment held by one of the angels in "The Baptism of Christ" by Andrea del Verrocchio and Leonardo da Vinci belong?
  - expected: Jesus; answered: The garment belongs to the angel painted by Leonardo da Vinci.
  - planner query: who painted the angel holding Jesus' clothes in The Baptism of Christ by Verrocchio and Leonardo
  - planner query: what part of The Baptism of Christ was painted by Leonardo da Vinci specifically regarding the angel with the garment
  - planner query: did Leonardo da Vinci paint the left angel holding the cloth in The Baptism of Christ
  - planner query: what does the garment held by the angel symbolize in The Baptism of Christ by Verrocchio and Leonardo
  - planner query: why is the angel holding Jesus' clothes significant in the painting
  - planner query: how does the depiction of the angel's clothing contribute to the overall meaning of the artwork
- **simpleqa-841**: In what year did Washington, D.C.'s Gay Pride Day first name a person of color as the Grand Marshal of its parade?
  - expected: 1983; answered: No verified answer.
  - planner query: when was the first person of color named grand marshal for Washington D.C. gay pride day
  - planner query: history of Washington D.C. Pride parade with first Black or person of color as grand marshal
  - planner query: first year a person of color served as grand marshal in Capital Pride D.C.
- **simpleqa-1721**: Why was Bessie Smith dismissed from Black Swan Records during auditions?
  - expected: she was considered too rough; answered: Bessie Smith was dismissed for her rough singing style, which executives found unrefined.
  - the quick search returned no results
  - planner query: What were the reasons given for Bessie Smith's dismissal from Black Swan Records during audition process
  - planner query: Did Bessie Smith face any racial discrimination when auditioning for Black Swan Records
  - planner query: Were there any official records or statements about Bessie Smith being rejected by Black Swan Records

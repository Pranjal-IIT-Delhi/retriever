# simpleqa-941

**Question:** What is the first and last name of the first woman to chair the American Heart Association Board of Directors?

Category: simpleqa · as_of: - · mode rounds, budget standard
The system assumes you cache the prompt and schema where you host the model. Tokens: 1709 of question material; fixed apart, not in that count: system prompt 552 + schema 1782 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)).
Model requests stopped before sending: 1. Seconds: 23.9.

## Queries

1. What is the first and last name of the first woman to chair the American Heart Association Board of Directors?
2. first last first woman chair American Heart Association Board Directors

## Search calls

| provider | query | outcome | results | seconds | error |
|---|---|---|---|---|---|
| exa | What is the first and last name of the first woman to chair the American Heart Association Board of Directors? | results | 6 | 1.078 |  |
| tavily | first last first woman chair American Heart Association Board Directors | results | 6 | 1.25 |  |
| exa | first last first woman chair American Heart Association Board Directors | results | 6 | 1.422 |  |
| jina | first last first woman chair American Heart Association Board Directors | results | 6 | 1.563 |  |
| jina | What is the first and last name of the first woman to chair the American Heart Association Board of Directors? | results | 6 | 1.578 |  |
| tavily | What is the first and last name of the first woman to chair the American Heart Association Board of Directors? | results | 6 | 1.734 |  |
| wikipedia | What is the first and last name of the first woman to chair the American Heart Association Board of Directors? | results | 6 | 4.265 |  |
| wikipedia | first last first woman chair American Heart Association Board Directors | results | 6 | 10.266 |  |

Retries after rate limits: 0.

## Pages picked

| rank | verdict | site | title | note | url |
|---|---|---|---|---|---|
| 1 | read | nuggetpedia.com | NuggetPedia — Governed Atomic Knowledge |  (via search provider's copy) | https://nuggetpedia.com/nugget/nw-2026-0035510 |
| 2 | read | affairoftheheartdc.com | https://affairoftheheartdc.com/history/ |  (via search provider's copy) | https://affairoftheheartdc.com/history |
| 3 | read | heart.org | New American Heart Association board chair Marsha Jones knows all about navigating challenges \| American Heart Association |  | https://www.heart.org/en/around-the-aha/new-aha-board-chair-marsha-jones-knows-all-about-navigating-challenges |
| 4 | read | heart.org | About Us \| American Heart Association |  | https://www.heart.org/en/about-us |
| 5 | read | en.wikipedia.org | Timeline of African-American firsts |  | https://en.wikipedia.org/wiki/Timeline_of_African-American_firsts |
| 6 | read | professional.heart.org | Women in Research - Professional Heart Daily \| American Heart Association |  | https://www.professional.heart.org/en/research-programs/women-in-aha-research |
| 7 | read | heart.org | Historical Timeline of the American Heart Association |  | https://www.heart.org/-/media/files/about-us/history/history-of-the-american-heart-association.pdf |
| 8 | read | en.wikipedia.org | List of American women's firsts |  | https://en.wikipedia.org/wiki/List_of_American_women%27s_firsts |

## Search results not picked

(none)

## Passages selected

Finding: error APIStatusError: Error code: 418 - round input dump: not sent to a model

### P1: NuggetPedia — Governed Atomic Knowledge (140 words)

https://nuggetpedia.com/nugget/nw-2026-0035510  

````text
NuggetPedia — Governed Atomic Knowledge

# Anne Golden become the first woman to chair the American Heart Association board of directors 1991.

### Structured Triple

Subject Anne Golden

Predicate become the first woman to chair the American Heart Association board of directors

Object 1991

### Sources (1)

- SimpleQA sq-2600

dataset· Retrieved Mar 7, 2026

### Governance

Contributed by

391f4c7a...

Validated by

0 agents

Lifecycle

active

▲ 0 0.0 ▼ 0

Last updated Dec 14, 2026 · Governance G4

### Metadata

Confidence

56%

State

active

Scope

public

Kind

Fact

Type

finding

Domain

factual_qa

Governance

G4

Version

v1

Subject

Anne Golden

Predicate

become the first woman to chair the American Heart Association board of directors

Object

1991

Valid from

Dec 31, 1990

Valid until

Dec 30, 1991

Health

0.43

Votes

+0 / -0

Created

Mar 7, 2026

NP

NuggetPedia © 2026
````

### P2: https://affairoftheheartdc.com/history/ (130 words)

https://affairoftheheartdc.com/history  

````text
The founders asked many of their friends to join in their efforts. Mrs. Magruder MacDonald (Helen) was chosen to be the first president of the Women’s Board. In 1950, Mrs. Bernard Walsh (Agnes), whose husband was a prominent cardiologist, became chairman of the Board. Agnes brought many of her friends to the Women’s Board, among them Lyn Carroll, Lou Fraser, Dorothy McFarlane, Hope Riding Miller, Ruby Conger, and Mae Earnest (then Whitley). Margaret Wimsatt became chairman the following year and added her friends to the roster. Mrs. Charles A. Camalier (Anne) and Mrs. J. Willard Marriott (Donna) served as chairmen in the last quarter of the century and continue to be key members of the Board today.

The purpose of the Women’s Board has remained the same through the years:
````

### P3: https://affairoftheheartdc.com/history/ (107 words)

https://affairoftheheartdc.com/history  

````text
The Women’s Board enjoys a long and interesting history, with consistent threads running through over 70 years. From its inception, visionary women from the Greater Washington region have been instrumental in the organization’s growth and continued vitality. In 1948, Jocelyn Moran, a board member of the American Heart Association, asked Nancy Clagett to help her with a luncheon to benefit the AHA. This first luncheon was held in the Blue Room at the Shoreham Hotel. Margaret Wimsatt attended the luncheon as Nancy’s guest. The next year, Margaret was asked to help with the luncheon, and the three women formed the Women’s Board of the American Heart Association.
````

### P4: Women in Research (175 words)

https://www.professional.heart.org/en/research-programs/women-in-aha-research  

````text
Dr. Albert is the first woman of color and Black female to serve as the Heart Association's president and the first person in history to concurrently serve as president of three distinguished cardiovascular medical societies. Currently, she is the Walter A. Haas-Lucie Stern Endowed Chair in Cardiology and Professor in Medicine at the University of California at San Francisco (UCSF), Admissions Dean for UCSF Medical School and Director of the Center for the Study of Adversity and Cardiovascular Disease. Dr. Albert was the recipient of the organization's most prestigious award, the Merit Award, in 2018 (see more above on this page) and received a COVID-10 Rapid Response Grant in 2020.
Mariell Jessup, MD, FAHA - 2013-2014
 Dr. Jessup is a renowned thought leader in heart failure research, prevention and treatment. In addition to serving as the Association's president, she chaired the Heart Failure Guidelines writing group in 2009, the committee on Scientific Sessions Program In 2009 and 2010. She received the 2018 Gold Heart Award and currently serves as the chief science and medical officer.
````

### P5: Historical Timeline of the American Heart Association (124 words)

https://www.heart.org/-/media/files/about-us/history/history-of-the-american-heart-association.pdf  

````text
the FDA. The syndrome is a life-threatening condition for premature infants with heart 
and lung defects.
1990 – First AHA cookbook on reducing sodium 
The AHA publishes “Low-Salt Cookbook,” which has been in continuous print for more 
than 30 years, with more than a million copies sold. 
1990 – Facts about your food
The AHA provides feedback on the Nutrition Labeling and Education Act. In 1993, the 
federal government, with AHA input, implements a standardized Nutrition Facts label.

Since then, consumers have been able to easily find nutritional information on most 
packaged foods. 
1991 – Board’s first female chairperson
Anne Golden, a longtime public school leader in Walla Walla, Washington, becomes 
the first woman to chair the AHA board of directors. Golden spearheads the
````

### P6: Timeline of African-American firsts - Wikipedia (154 words)

https://en.wikipedia.org/wiki/Timeline_of_African-American_firsts  
Context: 1975

````text
- First African-American woman chair of the NAACP National Board of Directors: Margaret Bush Wilson[718]
- First woman and first African American woman to earn tenure at MIT Sloan School of Management: Phyllis Ann Wallace[383]
1976
- First African-American female elected officer of an international labor union: Addie L. Wyatt
- First African American to become president of the American Library Association: Clara Stanton Jones, who served as its acting president from April 11 to July 22, 1976, and then its president from July 22, 1976, to 1977[719]
- First African American to win a major party nomination for statewide office in the Southern United States since the Reconstruction era: Asa T. Spaulding Jr.[720]
- First African-American lawyer from the Deep South to be appointed to the federal judiciary – the United States Military Court of Appeals (now the United States Court of Appeals for the Armed Forces) in Washington, D.C.: Matthew J. Perry
````

### P7: New American Heart Association board chair Marsha Jones knows all about navigating challenges (122 words)

https://www.heart.org/en/around-the-aha/new-aha-board-chair-marsha-jones-knows-all-about-navigating-challenges  

````text
New American Heart Association board chair Marsha Jones knows all about navigating challenges

Early on a Tuesday morning, Marsha Jones was meeting in a corporate boardroom with about 25 colleagues, all fellow women financial advisers. They'd come from around the world to discuss how their company could better support their careers.
They heard a loud noise.
The boardroom concierge rushed in and said, "There's been an accident."
An airplane had hit the building across the street. The World Trade Center.
Another plane hit the second twin tower while Jones and the other women navigated 33 flights of stairs. Exiting the building, they entered pandemonium.
They saw debris falling. People, too.
"There's no point in staying here," someone said. "We need to move!"
````

### P8: Women in Research (162 words)

https://www.professional.heart.org/en/research-programs/women-in-aha-research  

````text
Dr. Healy was a cardiologist and the first female director of the National Institutes of Health (NIH). During her time as Association president, her primary mission was to convince the public and medical community that heart disease was also a woman's disease, "not a man's disease in disguise." She attended Harvard Medical School on a full scholarship and was one of 10 women in her class of 120. After graduating cum laude and finishing her post-doctoral training, she was the first woman to join Harvard Medical School's full-time faculty in cardiology.
Mary Jane Jesse, MD - 1982-1983
 Dr. Jesse graduated from the College of Physicians & Surgeons, Columbia University at the age of 41. She was board certified in both pediatrics and cardiology. At age 67, she became the Associate Senior Vice President and Associate Provost for Health Affairs and president-elect and president of the Association. After her Heart Association term of office, she became the Senior Vice President for Scientific Affairs.
````

## Prompt as sent

### System

````text
You answer a question from source passages, for a reader who wants to understand quickly. Today's date is 2026-12-17. Write in the language the question is written in.

You get the question, passages (P1, P2, ...) and, after the first round, the answer so far and the facts it cites (C1, C2, ...). In one reply:

1. facts: the quotes you rely on. For each, copy the exact words of ONE passage that state the fact, 6 to 40 words, character for character, without adding or changing anything; set passage_id to that passage and give it a new id (F1, F2, ...). A fact whose quote is not in the passage it names is thrown out, and so is every item that cites only it. Keep the subject exact: never take a fact about one thing for another thing the passage mentions.
2. answer: the whole answer. Keep what is still right in the answer so far and extend or correct it with the new facts. Every item lists in `claims` the ids of the facts it relies on (new F ids or earlier C ids). Use only those facts: never add numbers, dates, names, causes or conclusions from memory. If the facts only partly answer the question, say so in caveats.
   - When a number must be worked out from the facts' numbers (a difference between years, a total, a unit conversion), do not work it out: put the calculation in `calc` ("2011 - 1969", "3.2 m to ft") and write {result} in the text where the number goes. Code works it out.
   - tldr: the direct answer first, at most 25 words. Then only the blocks that help, listed in `sections` in reading order: key_points (2-5; `term` in 1-4 words, `text` one or two short sentences), numbers, table (comparing 2+ things), steps, tradeoffs, example, caveats, details, glossary. Short sentences, everyday words, no filler. Leave unused blocks empty: [] for lists, null for table, tradeoffs and example.
3. assumption: if the question takes for granted something unusual that may not be true (that a thing exists, that an event happened), that as one plain sentence ("A human has walked on Mars."). Otherwise empty; most questions have none.
4. follow_ups: what the question asks that the facts do not answer yet, as up to 3 standalone questions to search for (names spelled out, no search operators). Empty when the answer is complete.
````

### User

````text
QUESTION:
What is the first and last name of the first woman to chair the American Heart Association Board of Directors?

ANSWER SO FAR:
(none yet)

FACTS ALREADY VERIFIED:
(none yet)

PASSAGES:
[P1] (from NuggetPedia — Governed Atomic Knowledge)
NuggetPedia — Governed Atomic Knowledge

# Anne Golden become the first woman to chair the American Heart Association board of directors 1991.

### Structured Triple

Subject Anne Golden

Predicate become the first woman to chair the American Heart Association board of directors

Object 1991

### Sources (1)

- SimpleQA sq-2600

dataset· Retrieved Mar 7, 2026

### Governance

Contributed by

391f4c7a...

Validated by

0 agents

Lifecycle

active

▲ 0 0.0 ▼ 0

Last updated Dec 14, 2026 · Governance G4

### Metadata

Confidence

56%

State

active

Scope

public

Kind

Fact

Type

finding

Domain

factual_qa

Governance

G4

Version

v1

Subject

Anne Golden

Predicate

become the first woman to chair the American Heart Association board of directors

Object

1991

Valid from

Dec 31, 1990

Valid until

Dec 30, 1991

Health

0.43

Votes

+0 / -0

Created

Mar 7, 2026

NP

NuggetPedia © 2026

[P2] (from https://affairoftheheartdc.com/history/)
The founders asked many of their friends to join in their efforts. Mrs. Magruder MacDonald (Helen) was chosen to be the first president of the Women’s Board. In 1950, Mrs. Bernard Walsh (Agnes), whose husband was a prominent cardiologist, became chairman of the Board. Agnes brought many of her friends to the Women’s Board, among them Lyn Carroll, Lou Fraser, Dorothy McFarlane, Hope Riding Miller, Ruby Conger, and Mae Earnest (then Whitley). Margaret Wimsatt became chairman the following year and added her friends to the roster. Mrs. Charles A. Camalier (Anne) and Mrs. J. Willard Marriott (Donna) served as chairmen in the last quarter of the century and continue to be key members of the Board today.

The purpose of the Women’s Board has remained the same through the years:

[P3] (from https://affairoftheheartdc.com/history/)
The Women’s Board enjoys a long and interesting history, with consistent threads running through over 70 years. From its inception, visionary women from the Greater Washington region have been instrumental in the organization’s growth and continued vitality. In 1948, Jocelyn Moran, a board member of the American Heart Association, asked Nancy Clagett to help her with a luncheon to benefit the AHA. This first luncheon was held in the Blue Room at the Shoreham Hotel. Margaret Wimsatt attended the luncheon as Nancy’s guest. The next year, Margaret was asked to help with the luncheon, and the three women formed the Women’s Board of the American Heart Association.

[P4] (from Women in Research)
Dr. Albert is the first woman of color and Black female to serve as the Heart Association's president and the first person in history to concurrently serve as president of three distinguished cardiovascular medical societies. Currently, she is the Walter A. Haas-Lucie Stern Endowed Chair in Cardiology and Professor in Medicine at the University of California at San Francisco (UCSF), Admissions Dean for UCSF Medical School and Director of the Center for the Study of Adversity and Cardiovascular Disease. Dr. Albert was the recipient of the organization's most prestigious award, the Merit Award, in 2018 (see more above on this page) and received a COVID-10 Rapid Response Grant in 2020.
Mariell Jessup, MD, FAHA - 2013-2014
 Dr. Jessup is a renowned thought leader in heart failure research, prevention and treatment. In addition to serving as the Association's president, she chaired the Heart Failure Guidelines writing group in 2009, the committee on Scientific Sessions Program In 2009 and 2010. She received the 2018 Gold Heart Award and currently serves as the chief science and medical officer.

[P5] (from Historical Timeline of the American Heart Association)
the FDA. The syndrome is a life-threatening condition for premature infants with heart 
and lung defects.
1990 – First AHA cookbook on reducing sodium 
The AHA publishes “Low-Salt Cookbook,” which has been in continuous print for more 
than 30 years, with more than a million copies sold. 
1990 – Facts about your food
The AHA provides feedback on the Nutrition Labeling and Education Act. In 1993, the 
federal government, with AHA input, implements a standardized Nutrition Facts label.

Since then, consumers have been able to easily find nutritional information on most 
packaged foods. 
1991 – Board’s first female chairperson
Anne Golden, a longtime public school leader in Walla Walla, Washington, becomes 
the first woman to chair the AHA board of directors. Golden spearheads the

[P6] (from Timeline of African-American firsts - Wikipedia; 1975)
- First African-American woman chair of the NAACP National Board of Directors: Margaret Bush Wilson[718]
- First woman and first African American woman to earn tenure at MIT Sloan School of Management: Phyllis Ann Wallace[383]
1976
- First African-American female elected officer of an international labor union: Addie L. Wyatt
- First African American to become president of the American Library Association: Clara Stanton Jones, who served as its acting president from April 11 to July 22, 1976, and then its president from July 22, 1976, to 1977[719]
- First African American to win a major party nomination for statewide office in the Southern United States since the Reconstruction era: Asa T. Spaulding Jr.[720]
- First African-American lawyer from the Deep South to be appointed to the federal judiciary – the United States Military Court of Appeals (now the United States Court of Appeals for the Armed Forces) in Washington, D.C.: Matthew J. Perry

[P7] (from New American Heart Association board chair Marsha Jones knows all about navigating challenges)
New American Heart Association board chair Marsha Jones knows all about navigating challenges

Early on a Tuesday morning, Marsha Jones was meeting in a corporate boardroom with about 25 colleagues, all fellow women financial advisers. They'd come from around the world to discuss how their company could better support their careers.
They heard a loud noise.
The boardroom concierge rushed in and said, "There's been an accident."
An airplane had hit the building across the street. The World Trade Center.
Another plane hit the second twin tower while Jones and the other women navigated 33 flights of stairs. Exiting the building, they entered pandemonium.
They saw debris falling. People, too.
"There's no point in staying here," someone said. "We need to move!"

[P8] (from Women in Research)
Dr. Healy was a cardiologist and the first female director of the National Institutes of Health (NIH). During her time as Association president, her primary mission was to convince the public and medical community that heart disease was also a woman's disease, "not a man's disease in disguise." She attended Harvard Medical School on a full scholarship and was one of 10 women in her class of 120. After graduating cum laude and finishing her post-doctoral training, she was the first woman to join Harvard Medical School's full-time faculty in cardiology.
Mary Jane Jesse, MD - 1982-1983
 Dr. Jesse graduated from the College of Physicians & Surgeons, Columbia University at the age of 41. She was board certified in both pediatrics and cardiology. At age 67, she became the Associate Senior Vice President and Associate Provost for Health Affairs and president-elect and president of the Association. After her Heart Association term of office, she became the Senior Vice President for Scientific Affairs.

````

## Errors and warnings

(none)

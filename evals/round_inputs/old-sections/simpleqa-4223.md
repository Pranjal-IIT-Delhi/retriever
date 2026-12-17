# simpleqa-4223

**Question:** Who received the SIGMOD Edgar F. Codd Innovations Award in 1995?

Category: simpleqa · as_of: - · mode rounds, budget standard
The system assumes you cache the prompt and schema where you host the model. Tokens: 1764 of question material; fixed apart, not in that count: system prompt 552 + schema 1782 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)).
Model requests stopped before sending: 1. Seconds: 13.2.

## Queries

1. Who received the SIGMOD Edgar F. Codd Innovations Award in 1995?
2. received SIGMOD Edgar F Codd Innovations Award 1995

## Search calls

| provider | query | outcome | results | seconds | error |
|---|---|---|---|---|---|
| tavily | received SIGMOD Edgar F Codd Innovations Award 1995 | results | 6 | 0.921 |  |
| exa | received SIGMOD Edgar F Codd Innovations Award 1995 | results | 6 | 1.015 |  |
| tavily | Who received the SIGMOD Edgar F. Codd Innovations Award in 1995? | results | 6 | 1.453 |  |
| exa | Who received the SIGMOD Edgar F. Codd Innovations Award in 1995? | results | 6 | 1.703 |  |
| jina | received SIGMOD Edgar F Codd Innovations Award 1995 | results | 6 | 3.625 |  |
| jina | Who received the SIGMOD Edgar F. Codd Innovations Award in 1995? | results | 6 | 3.796 |  |
| wikipedia | Who received the SIGMOD Edgar F. Codd Innovations Award in 1995? | results | 6 | 4.265 |  |
| wikipedia | received SIGMOD Edgar F Codd Innovations Award 1995 | results | 6 | 10.312 |  |

Retries after rate limits: 0.

## Pages picked

| rank | verdict | site | title | note | url |
|---|---|---|---|---|---|
| 1 | read | sigmod.org | David DeWitt — 1995 SIGMOD Edgar F. Codd Innovations Award – ACM SIGMOD |  | https://www.sigmod.org/sigmod-awards/people/david-dewitt/ |
| 2 | read | sigmod.org | SIGMOD Edgar F. Codd Innovations Award |  | https://www.sigmod.org/sigmod-awards/sigmod-edgar-f-codd-innovations-award/ |
| 3 | read | wikiwand.com | SIGMOD Edgar F. Codd Innovations Award - Wikiwand |  | https://www.wikiwand.com/en/articles/SIGMOD_Edgar_F._Codd_Innovations_Award |
| 4 | read | sigmod.org | SIGMOD Awards |  | https://www.sigmod.org/sigmod-awards/ |
| 5 | read | handwiki.org | SIGMOD Edgar F. Codd Innovations Award - HandWiki |  | https://handwiki.org/wiki/SIGMOD_Edgar_F._Codd_Innovations_Award |
| 6 | read | en.wikipedia.org | SIGMOD Edgar F. Codd Innovations Award |  | https://en.wikipedia.org/wiki/SIGMOD_Edgar_F._Codd_Innovations_Award |
| 7 | read | en.wikipedia.org | SIGMOD |  | https://en.wikipedia.org/wiki/SIGMOD |
| 8 | not needed | en.wikipedia.org | SIGMOD Edgar F. Codd Innovations Award - Wikipedia |  | https://en.wikipedia.org/w/index.php?title=SIGMOD_Edgar_F._Codd_Innovations_Award&oldid=1301274859 |

## Search results not picked

(none)

## Passages selected

Finding: error APIStatusError: Error code: 418 - round input dump: not sent to a model

### P1: SIGMOD Edgar F. Codd Innovations Award - Wikipedia (129 words)

https://en.wikipedia.org/wiki/SIGMOD_Edgar_F._Codd_Innovations_Award  

````text
SIGMOD Edgar F. Codd Innovations Award
The ACM SIGMOD Edgar F. Codd Innovations Award is a lifetime research achievement award given by the ACM Special Interest Group on Management of Data, at its yearly flagship conference (also called SIGMOD). According to its homepage, it is given "for innovative and highly significant contributions of enduring value to the development, understanding, or use of database systems and databases".[1] The award has been given since 1992.
Until 2003, this award was known as the “SIGMOD Innovations Award.” In 2004, SIGMOD, with the unanimous approval of ACM Council, decided to rename the award to honor Dr. E.F. (Ted) Codd (1923 – 2003) who invented the relational data model and was responsible for the significant development of the database field as a scientific discipline.
````

### P2: SIGMOD Edgar F. Codd Innovations Award - Wikiwand (134 words)

https://www.wikiwand.com/en/articles/SIGMOD_Edgar_F._Codd_Innovations_Award  

````text
SIGMOD Edgar F. Codd Innovations Award
  
From Wikipedia, the free encyclopedia
  
The ACM SIGMOD Edgar F. Codd Innovations Award is a lifetime research achievement award given by the ACM Special Interest Group on Management of Data, at its yearly flagship conference (also called SIGMOD). According to its homepage, it is given "for innovative and highly significant contributions of enduring value to the development, understanding, or use of database systems and databases".[1] The award has been given since 1992.
Until 2003, this award was known as the “SIGMOD Innovations Award.” In 2004, SIGMOD, with the unanimous approval of ACM Council, decided to rename the award to honor Dr. E.F. (Ted) Codd (1923 – 2003) who invented the relational data model and was responsible for the significant development of the database field as a scientific discipline.
````

### P3: SIGMOD Edgar F. Codd Innovations Award (75 words)

https://handwiki.org/wiki/SIGMOD_Edgar_F._Codd_Innovations_Award  

````text
SIGMOD Edgar F. Codd Innovations Award
From HandWiki
The ACM SIGMOD Edgar F. Codd Innovations Award is a lifetime research achievement award given by the ACM Special Interest Group on Management of Data, at its yearly flagship conference (also called SIGMOD). According to its homepage, it is given "for innovative and highly significant contributions of enduring value to the development, understanding, or use of database systems and databases".[1] The award has been given since 1992.
````

### P4: SIGMOD Awards (246 words)

https://www.sigmod.org/sigmod-awards/  

````text
In 1992, ACM SIGMOD started the Annual SIGMOD Innovations Award and SIGMOD Contributions Award as part of its Awards Program. In 1999, a test-of-time award was introduced to honor a paper from ten years prior. In 2004, SIGMOD, with the unanimous approval of ACM Council, renamed the Innovations Award in honor of Dr. Edgar F. (Ted) Codd (1923 – 2003), who invented the relational data model that led to the significant development of the database field as a scientific discipline. In 2015, the System award was devised to recognize impactful systems (as opposed to papers). Finally, in 2025, ACM SIGMOD announced a new mentorship award, which was named after Hector Garcia-Molina. More details about each award are below.
The recipients will receive the awards at the annual ACM SIGMOD/PODS Conference in all cases. If the award is shared among multiple recipients, each will receive a plaque (up to 10 plaques per award), but the monetary prize will be shared.
Nominations are open all year. SIGMOD accepts award nominations on a continuous basis, with an annual cut-off date of February 15. See the Ongoing Call for SIGMOD Award Nominations for what to submit and how. (The 2026 call for nominations is kept for reference.) Click on the links below to navigate to a specific award, its committee (if applicable), and its recipients.
SIG-level awards
Conference-level awards
- SIGMOD Best Paper Award
- SIGMOD Best Demonstration Award
- SIGMOD Best Artifact Award
- SIGMOD Distinguished AEs and PCs
````

### P5: SIGMOD Edgar F. Codd Innovations Award - Wikipedia (78 words)

https://en.wikipedia.org/wiki/SIGMOD_Edgar_F._Codd_Innovations_Award  

````text
See also
[edit]
References
[edit]
- ↑ "SIGMOD Awards – SIGMOD Website".
- ↑ "H.V. Jagadish — 2026 SIGMOD Edgar F. Codd Innovations Award".
- ↑ "Carlo Zaniolo — 2025 SIGMOD Edgar F. Codd Innovations Award".
- ↑ "SIGMOD 2024 Awards".
- ↑ Dr. Laura Haas is the recipient of the 2015 SIGMOD Edgar F. Codd Innovation Award, SIGMOD, retrieved 2015-06-21.
- ↑ "International innovation award to Martin Kersten". CWI Amsterdam. 26 June 2014. Retrieved 26 June 2014.
````

### P6: SIGMOD Edgar F. Codd Innovations Award (308 words)

https://www.sigmod.org/sigmod-awards/sigmod-edgar-f-codd-innovations-award/  

````text
Inventor of the relational data model, who was responsible for the significant development of the database field as a scientific discipline. Known until 2003 as the SIGMOD Innovations Award, the award was renamed in his honor in 2004, with the unanimous approval of ACM Council.
Background: The SIGMOD Edgar F. Codd Innovations Award is for innovative and highly significant innovations of enduring value to the development, understanding, or use of data systems. The award is given annually (if there is at least one qualified candidate) and consists of a plaque plus an honorarium of $10,000.
Eligibility: Anyone except the current elected officers of SIGMOD (Chair, Vice Chair, and Treasurer), and members of the SIGMOD Awards Committee. Awards should be for innovations not already honored by a major ACM Award (e.g., the Turing Award, a SIGMOD Edgar F. Codd Innovations Award, or a SIGMOD Contributions Award). A candidate can be considered for multiple awards as long as each is for a distinct innovation.
Nomination: Anyone in the field can nominate one or more persons (self-nominations are excluded). Nominations should include a CV of the nominee, a proposed citation (up to 25 words), a succinct (100-250 words) description of the innovation, and a detailed statement to justify the nomination. Along with the nomination, up to three additional supporting letters should be submitted. Such letters should not be simple endorsements of the nomination, but convey additional factual information. The Awards Committee will evaluate all nominations and decide on zero or more winners. The Awards Committee itself is free to identify candidates for the award and is not required to pick among submitted nominations. The committee will automatically re-consider previously submitted nominations from the past two years. However, nominators are welcome to revise the supporting documents for such candidates if they so wish.
Previous winners of the Innovations Award are listed below.
````

### P7: SIGMOD - Wikipedia (131 words)

https://en.wikipedia.org/wiki/SIGMOD  

````text
In association with SIGACT and SIGAI, SIGMOD also sponsors the annual ACM Symposium on Principles of Database Systems (PODS) conference on the theoretical aspects of database systems. PODS began in 1982, and has been held jointly with the SIGMOD conference since 1991.[6]
Each year, the group gives out several awards to contributions to the field of data management. The most important of these is the SIGMOD Edgar F. Codd Innovations Award (named after the computer scientist Edgar F. Codd), which is awarded to "innovative and highly significant contributions of enduring value to the development, understanding, or use of database systems and databases". Additionally, SIGMOD presents a Best Paper Award[7] to recognize the highest quality paper at each conference, and Jim Gray Dissertation Award to the best Ph.D. thesis in data management.
````

### P8: SIGMOD Edgar F. Codd Innovations Award (53 words)

https://handwiki.org/wiki/SIGMOD_Edgar_F._Codd_Innovations_Award  

````text
See also
- List of computer science awards
References
- ↑ "SIGMOD Awards – SIGMOD Website". http://www.sigmod.org/sigmod-awards.
- ↑ Dr. Laura Haas is the recipient of the 2015 SIGMOD Edgar F. Codd Innovation Award, SIGMOD, retrieved 2015-06-21.
- ↑ "International innovation award to Martin Kersten". 26 June 2014. https://www.cwi.nl/news/2014/international-innovation-award-big-data-research-martin-kersten. Retrieved 26 June 2014.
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
Who received the SIGMOD Edgar F. Codd Innovations Award in 1995?

ANSWER SO FAR:
(none yet)

FACTS ALREADY VERIFIED:
(none yet)

PASSAGES:
[P1] (from SIGMOD Edgar F. Codd Innovations Award - Wikipedia)
SIGMOD Edgar F. Codd Innovations Award
The ACM SIGMOD Edgar F. Codd Innovations Award is a lifetime research achievement award given by the ACM Special Interest Group on Management of Data, at its yearly flagship conference (also called SIGMOD). According to its homepage, it is given "for innovative and highly significant contributions of enduring value to the development, understanding, or use of database systems and databases".[1] The award has been given since 1992.
Until 2003, this award was known as the “SIGMOD Innovations Award.” In 2004, SIGMOD, with the unanimous approval of ACM Council, decided to rename the award to honor Dr. E.F. (Ted) Codd (1923 – 2003) who invented the relational data model and was responsible for the significant development of the database field as a scientific discipline.

[P2] (from SIGMOD Edgar F. Codd Innovations Award - Wikiwand)
SIGMOD Edgar F. Codd Innovations Award
  
From Wikipedia, the free encyclopedia
  
The ACM SIGMOD Edgar F. Codd Innovations Award is a lifetime research achievement award given by the ACM Special Interest Group on Management of Data, at its yearly flagship conference (also called SIGMOD). According to its homepage, it is given "for innovative and highly significant contributions of enduring value to the development, understanding, or use of database systems and databases".[1] The award has been given since 1992.
Until 2003, this award was known as the “SIGMOD Innovations Award.” In 2004, SIGMOD, with the unanimous approval of ACM Council, decided to rename the award to honor Dr. E.F. (Ted) Codd (1923 – 2003) who invented the relational data model and was responsible for the significant development of the database field as a scientific discipline.

[P3] (from SIGMOD Edgar F. Codd Innovations Award)
SIGMOD Edgar F. Codd Innovations Award
From HandWiki
The ACM SIGMOD Edgar F. Codd Innovations Award is a lifetime research achievement award given by the ACM Special Interest Group on Management of Data, at its yearly flagship conference (also called SIGMOD). According to its homepage, it is given "for innovative and highly significant contributions of enduring value to the development, understanding, or use of database systems and databases".[1] The award has been given since 1992.

[P4] (from SIGMOD Awards)
In 1992, ACM SIGMOD started the Annual SIGMOD Innovations Award and SIGMOD Contributions Award as part of its Awards Program. In 1999, a test-of-time award was introduced to honor a paper from ten years prior. In 2004, SIGMOD, with the unanimous approval of ACM Council, renamed the Innovations Award in honor of Dr. Edgar F. (Ted) Codd (1923 – 2003), who invented the relational data model that led to the significant development of the database field as a scientific discipline. In 2015, the System award was devised to recognize impactful systems (as opposed to papers). Finally, in 2025, ACM SIGMOD announced a new mentorship award, which was named after Hector Garcia-Molina. More details about each award are below.
The recipients will receive the awards at the annual ACM SIGMOD/PODS Conference in all cases. If the award is shared among multiple recipients, each will receive a plaque (up to 10 plaques per award), but the monetary prize will be shared.
Nominations are open all year. SIGMOD accepts award nominations on a continuous basis, with an annual cut-off date of February 15. See the Ongoing Call for SIGMOD Award Nominations for what to submit and how. (The 2026 call for nominations is kept for reference.) Click on the links below to navigate to a specific award, its committee (if applicable), and its recipients.
SIG-level awards
Conference-level awards
- SIGMOD Best Paper Award
- SIGMOD Best Demonstration Award
- SIGMOD Best Artifact Award
- SIGMOD Distinguished AEs and PCs

[P5] (from SIGMOD Edgar F. Codd Innovations Award - Wikipedia)
See also
[edit]
References
[edit]
- ↑ "SIGMOD Awards – SIGMOD Website".
- ↑ "H.V. Jagadish — 2026 SIGMOD Edgar F. Codd Innovations Award".
- ↑ "Carlo Zaniolo — 2025 SIGMOD Edgar F. Codd Innovations Award".
- ↑ "SIGMOD 2024 Awards".
- ↑ Dr. Laura Haas is the recipient of the 2015 SIGMOD Edgar F. Codd Innovation Award, SIGMOD, retrieved 2015-06-21.
- ↑ "International innovation award to Martin Kersten". CWI Amsterdam. 26 June 2014. Retrieved 26 June 2014.

[P6] (from SIGMOD Edgar F. Codd Innovations Award)
Inventor of the relational data model, who was responsible for the significant development of the database field as a scientific discipline. Known until 2003 as the SIGMOD Innovations Award, the award was renamed in his honor in 2004, with the unanimous approval of ACM Council.
Background: The SIGMOD Edgar F. Codd Innovations Award is for innovative and highly significant innovations of enduring value to the development, understanding, or use of data systems. The award is given annually (if there is at least one qualified candidate) and consists of a plaque plus an honorarium of $10,000.
Eligibility: Anyone except the current elected officers of SIGMOD (Chair, Vice Chair, and Treasurer), and members of the SIGMOD Awards Committee. Awards should be for innovations not already honored by a major ACM Award (e.g., the Turing Award, a SIGMOD Edgar F. Codd Innovations Award, or a SIGMOD Contributions Award). A candidate can be considered for multiple awards as long as each is for a distinct innovation.
Nomination: Anyone in the field can nominate one or more persons (self-nominations are excluded). Nominations should include a CV of the nominee, a proposed citation (up to 25 words), a succinct (100-250 words) description of the innovation, and a detailed statement to justify the nomination. Along with the nomination, up to three additional supporting letters should be submitted. Such letters should not be simple endorsements of the nomination, but convey additional factual information. The Awards Committee will evaluate all nominations and decide on zero or more winners. The Awards Committee itself is free to identify candidates for the award and is not required to pick among submitted nominations. The committee will automatically re-consider previously submitted nominations from the past two years. However, nominators are welcome to revise the supporting documents for such candidates if they so wish.
Previous winners of the Innovations Award are listed below.

[P7] (from SIGMOD - Wikipedia)
In association with SIGACT and SIGAI, SIGMOD also sponsors the annual ACM Symposium on Principles of Database Systems (PODS) conference on the theoretical aspects of database systems. PODS began in 1982, and has been held jointly with the SIGMOD conference since 1991.[6]
Each year, the group gives out several awards to contributions to the field of data management. The most important of these is the SIGMOD Edgar F. Codd Innovations Award (named after the computer scientist Edgar F. Codd), which is awarded to "innovative and highly significant contributions of enduring value to the development, understanding, or use of database systems and databases". Additionally, SIGMOD presents a Best Paper Award[7] to recognize the highest quality paper at each conference, and Jim Gray Dissertation Award to the best Ph.D. thesis in data management.

[P8] (from SIGMOD Edgar F. Codd Innovations Award)
See also
- List of computer science awards
References
- ↑ "SIGMOD Awards – SIGMOD Website". http://www.sigmod.org/sigmod-awards.
- ↑ Dr. Laura Haas is the recipient of the 2015 SIGMOD Edgar F. Codd Innovation Award, SIGMOD, retrieved 2015-06-21.
- ↑ "International innovation award to Martin Kersten". 26 June 2014. https://www.cwi.nl/news/2014/international-innovation-award-big-data-research-martin-kersten. Retrieved 26 June 2014.

````

## Errors and warnings

(none)

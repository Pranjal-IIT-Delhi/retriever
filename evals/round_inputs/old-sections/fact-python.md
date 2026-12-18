# fact-python

**Question:** Who created the Python programming language?

Category: fact · as_of: - · mode rounds, budget standard
The system assumes you cache the prompt and schema where you host the model. Tokens: 1788 of question material; fixed apart, not in that count: system prompt 552 + schema 1782 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)).
Model requests stopped before sending: 1. Seconds: 24.3.

## Queries

1. Who created the Python programming language?
2. created Python programming language

## Search calls

| provider | query | outcome | results | seconds | error |
|---|---|---|---|---|---|
| tavily | Who created the Python programming language? | HTTPStatusError |  | 0.391 | Client error '432 ' for url 'https://api.tavily.com/search' For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432 |
| tavily | created Python programming language | HTTPStatusError |  | 0.406 | Client error '432 ' for url 'https://api.tavily.com/search' For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432 |
| exa | Who created the Python programming language? | results | 6 | 0.906 |  |
| exa | created Python programming language | results | 6 | 0.953 |  |
| jina | created Python programming language | results | 6 | 1.781 |  |
| jina | Who created the Python programming language? | results | 6 | 2.812 |  |
| wikipedia | Who created the Python programming language? | results | 6 | 14.578 |  |
| wikipedia | created Python programming language | results | 6 | 20.484 |  |

Retries after rate limits: 0.

## Pages picked

| rank | verdict | site | title | note | url |
|---|---|---|---|---|---|
| 1 | read | en.wikipedia.org | Outline of the Python programming language |  | https://en.wikipedia.org/wiki/Outline_of_the_Python_programming_language |
| 2 | read | en.wikipedia.org | Guido van Rossum |  | https://en.wikipedia.org/wiki/Guido_van_Rossum |
| 3 | read | gvanrossum.github.io | Guido van Rossum - Brief Bio |  | https://gvanrossum.github.io/bio.html |
| 4 | read | docs.python.org | History and License — Python 3.15.3 documentation |  | https://docs.python.org/3/license.html |
| 5 | read | cwi.nl | 25 Years of Python at CWI |  | https://www.cwi.nl/en/news/25-years-of-python-at-cwi/ |
| 6 | not needed | pythoninstitute.org | About Python |  | https://pythoninstitute.org/about-python |
| 7 | not needed | en.wikipedia.org | Python (programming language) |  | https://en.wikipedia.org/wiki/Python_%28programming_language%29 |
| 8 | read | gvanrossum.github.io | Personal History - part 1, CWI - The History of Python |  | https://gvanrossum.github.io/python-history/personal-history-part-1-cwi.html |

## Search results not picked

- Python (programming language): https://en.wikipedia.org/wiki/Python_(programming_language)

## Passages selected

Finding: error APIStatusError: Error code: 418 - round input dump: not sent to a model

### P1: Guido van Rossum - Wikipedia (128 words)

https://en.wikipedia.org/wiki/Guido_van_Rossum  

````text
Guido van Rossum (Dutch: [ˈxidoː vɑn ˈrɔsʏm]; born 31 January 1956) is a Dutch programmer. He is the creator of the Python programming language, for which he was the "benevolent dictator for life" (BDFL) until he stepped down from the position on 12 July 2018.[4][5] He remained a member of the Python Steering Council through 2019, and withdrew from nominations for the 2020 election.[6]
Life and education
[edit]
Van Rossum was born and raised in the Netherlands, where he received a master's degree in mathematics and computer science from the University of Amsterdam in 1982. He received a bronze medal in 1974 in the International Mathematical Olympiad.[7] His brother, Just van Rossum, is a type designer and programmer who designed the typeface used in the "Python Powered" logo.[8]
````

### P2: Guido van Rossum - Brief Bio (345 words)

https://gvanrossum.github.io/bio.html  

````text
Guido van Rossum - Brief Bio
 
Here's a brief bio that I send to people who ask me for
one.  You can also use either of the photos above: the one on the left
was taken in 2006, the one on the right in 2019.
Click for larger versions.
Guido van Rossum is the creator of the Python programming language. He
grew up in the Netherlands and studied at the University of Amsterdam,
where he graduated with a Master's Degree in Mathematics and Computer
Science. His first job after college was as a programmer at CWI, where
he worked on the ABC language, the Amoeba distributed operating
system, and a variety of multimedia projects. During this time he
created Python as a side project. He then moved to the United States to
take a job at a non-profit research lab in Virginia, married a Texan,
worked for several other startups, and moved to California. In
2005 he joined Google, where he obtained the rank of Senior Staff
Engineer, and in 2013 he started working for Dropbox as a Principal
Engineer. In October 2019 he retired. After a short retirement he joined
Microsoft as Distinguished Engineer in 2020,
which position he relinquished in 2026 to retire (again!).
Until 2018 he was Python's
BDFL (Benevolent Dictator For Life), and he is still deeply involved
in the Python community. Guido and his family live in
Silicon Valley, where they love hiking, biking and birding.
Shorter:
Guido van Rossum created Python in 1990 while working at CWI in Amsterdam.
He was the language's BDFL until he stepped down in 2018.
He has held various tech jobs, including Senior Staff Engineer at Google,
Principal Engineer at Dropbox,
and Distinguished Engineer at Microsoft.
He is now retired.
Born and raised in the Netherlands, he moved to the US in 1995
and currently lives with his family in the San Francisco Bay Area.
Guido's home on the web is http://www.python.org/~guido/.
More photos
  
    Except where otherwise noted, and excluding third-party photos and artwork,
    content on this site is licensed under
    CC BY-NC-SA 4.0.
````

### P3: History and License (143 words)

https://docs.python.org/3/license.html  

````text
History and License¶
History of the software¶
Python was created in the early 1990s by Guido van Rossum at Stichting Mathematisch Centrum (CWI, see https://www.cwi.nl) in the Netherlands as a successor of a language called ABC. Guido remains Python’s principal author, although it includes many contributions from others.
In 1995, Guido continued his work on Python at the Corporation for National Research Initiatives (CNRI, see https://www.cnri.reston.va.us) in Reston, Virginia where he released several versions of the software.
In May 2000, Guido and the Python core development team moved to BeOpen.com to form the BeOpen PythonLabs team. In October of the same year, the PythonLabs team moved to Digital Creations, which became Zope Corporation. In 2001, the Python Software Foundation (PSF, see https://www.python.org/psf/) was formed, a non-profit organization created specifically to own Python-related Intellectual Property. Zope Corporation was a sponsoring member of the PSF.
````

### P4: Guido van Rossum - Wikipedia (73 words)

https://en.wikipedia.org/wiki/Guido_van_Rossum  
Context: Guido van Rossum

````text
| Guido van Rossum |  | 
|---|---|
|  Van Rossum in 2024 |  | 
| Born | 31 January 1956[1] | 
| Education | University of Amsterdam (BS) | 
| Occupations | Computer programmer, author | 
| Employer | Retired | 
| Known for | Creating the Python programming language | 
| Children | 1[3] | 
| Awards | Award for the Advancement of Free Software (2001) | 
| Website | gvanrossum.github.io |
````

### P5: Outline of the Python programming language - Wikipedia (120 words)

https://en.wikipedia.org/wiki/Outline_of_the_Python_programming_language  

````text
The following outline is provided as an overview of and topical guide to Python:
Python is a general-purpose, interpreted, object-oriented, functional, multi-paradigm, and dynamically typed programming language known for its emphasis on code readability
and broad standard library. Python was created by Guido van Rossum and first released in 1991. It emphasizes code readability and developer productivity.[1][2][3]
What type of language is Python?
[edit]
- Programming language — artificial language designed to communicate instructions to a machine.
- Object-oriented programming — built primarily around objects and classes.
- Functional programming — supports functions as first-class objects.
- Scripting language — often used for automation and small programs.
- General-purpose programming language — designed for a wide variety of application domains.
````

### P6: 25 Years of Python at CWI (126 words)

https://www.cwi.nl/en/news/25-years-of-python-at-cwi/  

````text
At the ACM website an interview was published with Guido van Rossum on 25 years of Python in 2015. This popular programming language originates from research institute Centrum Wiskunde & Informatica (CWI) in Amsterdam, where Guido van Rossum designed Python in December 1989 and finished the first working draft some months after that in 1990 (before the first public release of version 0.9.0 on 20 February 1991).
Science journalist Bennie Mols, author of the ACM article, told his listeners more about the history of Python on Radio 5 in the programme De Kennis van Nu on 25 February 2015.
Mols also published an article in NRC on 2 March, 'De Python-dictator voor het leven', and in NRC.next, 'what: if(c&&e): "guido" (were > | |) hit.by a>bus?'
````

### P7: Guido van Rossum - Wikipedia (96 words)

https://en.wikipedia.org/wiki/Guido_van_Rossum  

````text
Van Rossum lives in Belmont, California, with his wife, Kim Knapp,[9] and their son.[10][11][12]
Work
[edit]
Centrum Wiskunde & Informatica
[edit]
While working at the Centrum Wiskunde & Informatica (CWI), Van Rossum wrote and contributed a glob() routine to BSD Unix in 1986[13][14] and helped develop the ABC programming language. He once stated, "I try to mention ABC's influence because I'm indebted to everything I learned during that project and to the people who worked on it."[15] He also created Grail, an early web browser written in Python, and engaged in discussions about the HTML standard.[16]
````

### P8: 25 Years of Python at CWI (108 words)

https://www.cwi.nl/en/news/25-years-of-python-at-cwi/  

````text
Guido van Rossum. Source: G. van Rossum.
Bennie Mols wrote for ACM: "For many years, Python has appeared on the list of the 10 most-utilized computer languages in the world. Companies like Dropbox, Google, Mozilla, and Walt Disney Animation Studios are large users of Python, as are banks, universities and institutions such as the U.S. National Aeronautics and Space Administration (NASA) and CERN (the European Organization for Nuclear Research).
Dutch software engineer Guido van Rossum created the language in 1990 while working at the Centre for Mathematics and Computer Science (CWI) in Amsterdam, The Netherlands. He named the language after the British comedy series Monty Python's Flying Circus.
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
Who created the Python programming language?

ANSWER SO FAR:
(none yet)

FACTS ALREADY VERIFIED:
(none yet)

PASSAGES:
[P1] (from Guido van Rossum - Wikipedia)
Guido van Rossum (Dutch: [ˈxidoː vɑn ˈrɔsʏm]; born 31 January 1956) is a Dutch programmer. He is the creator of the Python programming language, for which he was the "benevolent dictator for life" (BDFL) until he stepped down from the position on 12 July 2018.[4][5] He remained a member of the Python Steering Council through 2019, and withdrew from nominations for the 2020 election.[6]
Life and education
[edit]
Van Rossum was born and raised in the Netherlands, where he received a master's degree in mathematics and computer science from the University of Amsterdam in 1982. He received a bronze medal in 1974 in the International Mathematical Olympiad.[7] His brother, Just van Rossum, is a type designer and programmer who designed the typeface used in the "Python Powered" logo.[8]

[P2] (from Guido van Rossum - Brief Bio)
Guido van Rossum - Brief Bio
 
Here's a brief bio that I send to people who ask me for
one.  You can also use either of the photos above: the one on the left
was taken in 2006, the one on the right in 2019.
Click for larger versions.
Guido van Rossum is the creator of the Python programming language. He
grew up in the Netherlands and studied at the University of Amsterdam,
where he graduated with a Master's Degree in Mathematics and Computer
Science. His first job after college was as a programmer at CWI, where
he worked on the ABC language, the Amoeba distributed operating
system, and a variety of multimedia projects. During this time he
created Python as a side project. He then moved to the United States to
take a job at a non-profit research lab in Virginia, married a Texan,
worked for several other startups, and moved to California. In
2005 he joined Google, where he obtained the rank of Senior Staff
Engineer, and in 2013 he started working for Dropbox as a Principal
Engineer. In October 2019 he retired. After a short retirement he joined
Microsoft as Distinguished Engineer in 2020,
which position he relinquished in 2026 to retire (again!).
Until 2018 he was Python's
BDFL (Benevolent Dictator For Life), and he is still deeply involved
in the Python community. Guido and his family live in
Silicon Valley, where they love hiking, biking and birding.
Shorter:
Guido van Rossum created Python in 1990 while working at CWI in Amsterdam.
He was the language's BDFL until he stepped down in 2018.
He has held various tech jobs, including Senior Staff Engineer at Google,
Principal Engineer at Dropbox,
and Distinguished Engineer at Microsoft.
He is now retired.
Born and raised in the Netherlands, he moved to the US in 1995
and currently lives with his family in the San Francisco Bay Area.
Guido's home on the web is http://www.python.org/~guido/.
More photos
  
    Except where otherwise noted, and excluding third-party photos and artwork,
    content on this site is licensed under
    CC BY-NC-SA 4.0.

[P3] (from History and License)
History and License¶
History of the software¶
Python was created in the early 1990s by Guido van Rossum at Stichting Mathematisch Centrum (CWI, see https://www.cwi.nl) in the Netherlands as a successor of a language called ABC. Guido remains Python’s principal author, although it includes many contributions from others.
In 1995, Guido continued his work on Python at the Corporation for National Research Initiatives (CNRI, see https://www.cnri.reston.va.us) in Reston, Virginia where he released several versions of the software.
In May 2000, Guido and the Python core development team moved to BeOpen.com to form the BeOpen PythonLabs team. In October of the same year, the PythonLabs team moved to Digital Creations, which became Zope Corporation. In 2001, the Python Software Foundation (PSF, see https://www.python.org/psf/) was formed, a non-profit organization created specifically to own Python-related Intellectual Property. Zope Corporation was a sponsoring member of the PSF.

[P4] (from Guido van Rossum - Wikipedia; Guido van Rossum)
| Guido van Rossum |  | 
|---|---|
|  Van Rossum in 2024 |  | 
| Born | 31 January 1956[1] | 
| Education | University of Amsterdam (BS) | 
| Occupations | Computer programmer, author | 
| Employer | Retired | 
| Known for | Creating the Python programming language | 
| Children | 1[3] | 
| Awards | Award for the Advancement of Free Software (2001) | 
| Website | gvanrossum.github.io |

[P5] (from Outline of the Python programming language - Wikipedia)
The following outline is provided as an overview of and topical guide to Python:
Python is a general-purpose, interpreted, object-oriented, functional, multi-paradigm, and dynamically typed programming language known for its emphasis on code readability
and broad standard library. Python was created by Guido van Rossum and first released in 1991. It emphasizes code readability and developer productivity.[1][2][3]
What type of language is Python?
[edit]
- Programming language — artificial language designed to communicate instructions to a machine.
- Object-oriented programming — built primarily around objects and classes.
- Functional programming — supports functions as first-class objects.
- Scripting language — often used for automation and small programs.
- General-purpose programming language — designed for a wide variety of application domains.

[P6] (from 25 Years of Python at CWI)
At the ACM website an interview was published with Guido van Rossum on 25 years of Python in 2015. This popular programming language originates from research institute Centrum Wiskunde & Informatica (CWI) in Amsterdam, where Guido van Rossum designed Python in December 1989 and finished the first working draft some months after that in 1990 (before the first public release of version 0.9.0 on 20 February 1991).
Science journalist Bennie Mols, author of the ACM article, told his listeners more about the history of Python on Radio 5 in the programme De Kennis van Nu on 25 February 2015.
Mols also published an article in NRC on 2 March, 'De Python-dictator voor het leven', and in NRC.next, 'what: if(c&&e): "guido" (were > | |) hit.by a>bus?'

[P7] (from Guido van Rossum - Wikipedia)
Van Rossum lives in Belmont, California, with his wife, Kim Knapp,[9] and their son.[10][11][12]
Work
[edit]
Centrum Wiskunde & Informatica
[edit]
While working at the Centrum Wiskunde & Informatica (CWI), Van Rossum wrote and contributed a glob() routine to BSD Unix in 1986[13][14] and helped develop the ABC programming language. He once stated, "I try to mention ABC's influence because I'm indebted to everything I learned during that project and to the people who worked on it."[15] He also created Grail, an early web browser written in Python, and engaged in discussions about the HTML standard.[16]

[P8] (from 25 Years of Python at CWI)
Guido van Rossum. Source: G. van Rossum.
Bennie Mols wrote for ACM: "For many years, Python has appeared on the list of the 10 most-utilized computer languages in the world. Companies like Dropbox, Google, Mozilla, and Walt Disney Animation Studios are large users of Python, as are banks, universities and institutions such as the U.S. National Aeronautics and Space Administration (NASA) and CERN (the European Organization for Nuclear Research).
Dutch software engineer Guido van Rossum created the language in 1990 while working at the Centre for Mathematics and Computer Science (CWI) in Amsterdam, The Netherlands. He named the language after the British comedy series Monty Python's Flying Circus.

````

## Errors and warnings

- search tavily (Who created the Python programming language?): HTTPStatusError Client error '432 ' for url 'https://api.tavily.com/search'
For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432
- search tavily (created Python programming language): HTTPStatusError Client error '432 ' for url 'https://api.tavily.com/search'
For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432

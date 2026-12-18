# fact-austen

**Question:** Who wrote the novel Pride and Prejudice?

Category: fact · as_of: - · mode rounds, budget standard
The system assumes you cache the prompt and schema where you host the model. Tokens: 1840 of question material; fixed apart, not in that count: system prompt 552 + schema 1782 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)).
Model requests stopped before sending: 1. Seconds: 7.6.

## Queries

1. Who wrote the novel Pride and Prejudice?
2. wrote novel Pride Prejudice

## Search calls

| provider | query | outcome | results | seconds | error |
|---|---|---|---|---|---|
| wikipedia | Who wrote the novel Pride and Prejudice? | results | 6 | 0.828 |  |
| tavily | Who wrote the novel Pride and Prejudice? | results | 6 | 1.094 |  |
| exa | Who wrote the novel Pride and Prejudice? | results | 6 | 1.141 |  |
| tavily | wrote novel Pride Prejudice | results | 6 | 1.141 |  |
| exa | wrote novel Pride Prejudice | results | 6 | 1.156 |  |
| wikipedia | wrote novel Pride Prejudice | results | 6 | 1.297 |  |
| jina | wrote novel Pride Prejudice | results | 6 | 2.016 |  |
| jina | Who wrote the novel Pride and Prejudice? | results | 6 | 3.156 |  |

Retries after rate limits: 0.

## Pages picked

| rank | verdict | site | title | note | url |
|---|---|---|---|---|---|
| 1 | read | en.wikipedia.org | Pride and Prejudice - Wikipedia |  | https://en.wikipedia.org/wiki/Pride_and_Prejudice_(novel) |
| 2 | read | readifyai.com | Pride and Prejudice — Readipedia |  | https://readifyai.com/books/Pride%20and%20Prejudice |
| 3 | read | asmr.education | Who Wrote Pride and Prejudice? Author Jane Austen Explained · asmr.education |  | https://asmr.education/faq/lover/who-wrote-pride-and-prejudice-jane-austen |
| 4 | duplicate | en.wikipedia.org | Pride and Prejudice | same page as https://en.wikipedia.org/wiki/Pride_and_Prejudice_(novel) | https://en.wikipedia.org/wiki/Pride_and_Prejudice |
| 5 | read | janeausten.co.uk | Pride and Prejudice by Jane Austen \| History, Plot & Facts |  | https://janeausten.co.uk/blogs/pride-and-prejudice/pride-and-prejudice-an-overview?srsltid=AY6E9625YdssU-hTUyrejlkOxq5DnB5TgHxDZjipgMQUiCPrO5RdOzyP |
| 6 | read | janeaustens.house | Pride and Prejudice \| Jane Austen's House |  | https://janeaustens.house/jane-austen/novels/pride-and-prejudice/ |
| 7 | read | britannica.com | Pride and Prejudice \| Summary, Characters, Author, Book, Movie ... |  | https://www.britannica.com/topic/Pride-and-Prejudice |
| 8 | read | en.wikipedia.org | Pride and Prejudice and Zombies |  | https://en.wikipedia.org/wiki/Pride_and_Prejudice_and_Zombies |

## Search results not picked

(none)

## Passages selected

Finding: error APIStatusError: Error code: 418 - round input dump: not sent to a model

### P1: Pride and Prejudice by Jane Austen \| History, Plot & Facts - Jane Austen articles and blog (176 words)

https://janeausten.co.uk/blogs/pride-and-prejudice/pride-and-prejudice-an-overview?srsltid=AY6E9625YdssU-hTUyrejlkOxq5DnB5TgHxDZjipgMQUiCPrO5RdOzyP  

````text
Who Wrote Pride and Prejudice?
Pride and Prejudice was written by Jane Austen. It was her second published novel, following Sense and Sensibility in 1811, and like all of her novels published during her lifetime it did not carry her name; the title page simply read "By the Author of Sense and Sensibility". Austen was just twenty when she began the story. For more on her other novels, see The Novels of Jane Austen: A Primer or Refresher.
When Was Pride and Prejudice Written?
First published on the 28th of January in 1813, Pride and Prejudice was Jane Austen's second novel to be printed and its manuscript was initially written between 1796 and 1797 in Steventon, Hampshire. Austen completed the manuscript when she lived in the rectory and originally titled the novel First Impressions. On 1 November 1797, Austen's father gave the draft to the London bookseller Thomas Cadell in the hopes of it being published, but Cadell rejected the novel. The unpublished manuscript was returned to Austen and stayed in her possession for some time.
````

### P2: Pride and Prejudice - Wikipedia (150 words)

https://en.wikipedia.org/wiki/Pride_and_Prejudice_(novel)  

````text
Pride and Prejudice is a novel by English author Jane Austen. Written when she was aged 20–21, it was her third novel written and became the second to see print when it was published in 1813. A novel of manners, it follows the character development of Elizabeth Bennet, the protagonist of the book, who learns about the repercussions of hasty judgments and comes to appreciate the difference between superficial goodness and actual goodness.
Pride and Prejudice has consistently appeared near the top of lists of "most-loved books" among literary scholars and the reading public. It has become one of the most popular novels in English literature, with over 20 million copies sold, and has inspired many derivatives in modern literature.[1][2] For more than a century, dramatic adaptations, reprints, unofficial sequels, films, and TV versions of Pride and Prejudice have portrayed the characters and themes of the novel, reaching mass audiences.[3]
````

### P3: Pride and Prejudice (133 words)

https://readifyai.com/books/Pride%20and%20Prejudice  

````text
Pride and Prejudice
Pride and Prejudice is a novel by the English author Jane Austen, first published on 28 January 1813 by Thomas Egerton of London. Austen began writing it in 1796 under the working title First Impressions, completed the first draft in the summer of 1797, and later revised it before publication. It was her third completed novel and the second to appear in print, following Sense and Sensibility. The novel is set in the English countryside of Hertfordshire and Kent during the late eighteenth and early nineteenth centuries, and it follows the Bennet family: Mr and Mrs Bennet and their five daughters, Jane, Elizabeth, Mary, Kitty and Lydia. Because the family estate is entailed to a distant male cousin, Mr Collins, Mrs Bennet is determined to see her daughters married well.
````

### P4: Who Wrote Pride and Prejudice? Author Jane Austen Explained (167 words)

https://asmr.education/faq/lover/who-wrote-pride-and-prejudice-jane-austen  

````text
Who wrote the classic novel 'Pride and Prejudice'?
Few opening lines in English literature carry as much quiet electricity as "It is a truth universally acknowledged, that a single man in possession of a good fortune, must be in want of a wife." That sentence, laced with irony and social observation, has echoed through more than two centuries of reading, adaptation, and cultural conversation. The novel it belongs to, Pride and Prejudice, was written by Jane Austen and first published in January 1813. Understanding the author behind this work means stepping into the world of Regency England, a rural parsonage, and a young woman whose sharp wit reshaped the trajectory of the novel as a literary form.
TL;DR: Pride and Prejudice was written by Jane Austen and published in 1813. Austen composed the story during her years in Hampshire, England, drawing on keen social observation and a gift for ironic prose. The novel remains one of the most widely read and adapted works in the English language.
````

### P5: Pride and Prejudice by Jane Austen \| History, Plot & Facts - Jane Austen articles and blog (128 words)

https://janeausten.co.uk/blogs/pride-and-prejudice/pride-and-prejudice-an-overview?srsltid=AY6E9625YdssU-hTUyrejlkOxq5DnB5TgHxDZjipgMQUiCPrO5RdOzyP  

````text
How Was the Novel Received?
The novel was well received, with three favourable reviews in the first months following publication. Jan Fergus calls it "her most popular novel, both with the public and with her family and friends", and quotes David Gilson's A Bibliography of Jane Austen (Clarendon, 1982), where it is stated that Pride and Prejudice was referred to as "the fashionable novel" by Anne Isabella Milbanke, later to be the wife of Lord Byron. However, others did not agree. Charlotte Brontë wrote to noted critic and reviewer George Henry Lewes after reading his review published in Fraser's Magazine in 1847. He had praised Jane Austen's work and declared that he
"...would rather have written Pride and Prejudice, or Tom Jones, than any of the Waverley Novels".
````

### P6: Pride and Prejudice \| Jane Austen's House (274 words)

https://janeaustens.house/jane-austen/novels/pride-and-prejudice/  

````text
Pride and Prejudice
Jane Austen’s second published novel was Pride & Prejudice. Set amongst the landed gentry in the South of England, it explores contemporary anxiety around courtship, reputation and social expectations for women. The story centres on the Bennet family, whose five unmarried daughters are not in line to inherit their family estate and must therefore marry to secure their livelihoods. The heroine, Elizabeth Bennet, champions the importance of marrying for mutual love and respect, rather than for wealth or status, although in the end she manages to achieve both in her own marriage to Mr Darcy.
Jane first drafted the novel in 1796 in Steventon following a visit to Rowling, her brother Edward’s home in Kent. At this time the novel was called First Impressions. Jane extensively revised her manuscript from 1811-1812 in Chawton, at which time she also gave it a new title, Pride & Prejudice.
After the success of Sense & Sensibility, Egerton agreed to publish Pride & Prejudice at his own risk (rather than on commission), by purchasing the copyright. Jane had wished for £150 but accepted the negotiated £110. Pride & Prejudice was published in January 1813; building on her previous success, the title page described the novel as being ‘By the Author of “Sense & Sensibility”’. The first edition sold out quickly, followed by a second edition later that year and a third in 1817. Since Egerton had purchased the copyright, he profited from these sales whilst Jane did not.
 
First edition of Pride & Prejudice in three volumes, from the Museum’s collection
 
Title page of the first edition of Pride & Prejudice, from the Museum’s collection
````

### P7: Pride and Prejudice and Zombies - Wikipedia (133 words)

https://en.wikipedia.org/wiki/Pride_and_Prejudice_and_Zombies  

````text
Pride and Prejudice and Zombies is a 2009 parody novel by Seth Grahame-Smith. It is a mashup[1] combining Jane Austen's classic 1813 novel Pride and Prejudice with elements of modern zombie fiction, crediting Austen as co-author. It was published in April 2009 by Quirk Books and in October 2009 a Deluxe Edition was released, containing full-color images and additional zombie scenes.[2] The novel was adapted into a 2016 film starring Lily James and Sam Riley.
Background
[edit]
Quirk Books editor Jason Rekulak developed the idea for Pride and Prejudice and Zombies after comparing a list of "popular fanboy characters like ninjas, pirates, zombies, and monkeys" with a list of public domain book titles such as War and Peace, Crime and Punishment, and Wuthering Heights.[3][4] He turned the project over to writer Seth Grahame-Smith.[5]
````

### P8: Who Wrote Pride and Prejudice? Author Jane Austen Explained (126 words)

https://asmr.education/faq/lover/who-wrote-pride-and-prejudice-jane-austen  

````text
Austen's influence extends well beyond the boundaries of literary fiction. Her narrative techniques informed generations of novelists, from George Eliot to Zadie Smith. Her thematic concerns with social performance, economic pressure, and the gap between appearance and reality resonate in contemporary storytelling across media. To ask who wrote Pride and Prejudice is to open a door into one of the richest literary legacies in the Western canon, one that began in a Hampshire parsonage with a young woman, a pen, and an uncommonly sharp eye.
Key takeaways
- Pride and Prejudice was written by Jane Austen and first published in January 1813 by Thomas Egerton in London.
- Austen originally drafted the novel around 1796 under the title First Impressions and revised it significantly before publication.
````

## Prompt as sent

### System

````text
You answer a question from source passages, for a reader who wants to understand quickly. Today's date is 2026-12-16. Write in the language the question is written in.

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
Who wrote the novel Pride and Prejudice?

ANSWER SO FAR:
(none yet)

FACTS ALREADY VERIFIED:
(none yet)

PASSAGES:
[P1] (from Pride and Prejudice by Jane Austen | History, Plot & Facts - Jane Austen articles and blog)
Who Wrote Pride and Prejudice?
Pride and Prejudice was written by Jane Austen. It was her second published novel, following Sense and Sensibility in 1811, and like all of her novels published during her lifetime it did not carry her name; the title page simply read "By the Author of Sense and Sensibility". Austen was just twenty when she began the story. For more on her other novels, see The Novels of Jane Austen: A Primer or Refresher.
When Was Pride and Prejudice Written?
First published on the 28th of January in 1813, Pride and Prejudice was Jane Austen's second novel to be printed and its manuscript was initially written between 1796 and 1797 in Steventon, Hampshire. Austen completed the manuscript when she lived in the rectory and originally titled the novel First Impressions. On 1 November 1797, Austen's father gave the draft to the London bookseller Thomas Cadell in the hopes of it being published, but Cadell rejected the novel. The unpublished manuscript was returned to Austen and stayed in her possession for some time.

[P2] (from Pride and Prejudice - Wikipedia)
Pride and Prejudice is a novel by English author Jane Austen. Written when she was aged 20–21, it was her third novel written and became the second to see print when it was published in 1813. A novel of manners, it follows the character development of Elizabeth Bennet, the protagonist of the book, who learns about the repercussions of hasty judgments and comes to appreciate the difference between superficial goodness and actual goodness.
Pride and Prejudice has consistently appeared near the top of lists of "most-loved books" among literary scholars and the reading public. It has become one of the most popular novels in English literature, with over 20 million copies sold, and has inspired many derivatives in modern literature.[1][2] For more than a century, dramatic adaptations, reprints, unofficial sequels, films, and TV versions of Pride and Prejudice have portrayed the characters and themes of the novel, reaching mass audiences.[3]

[P3] (from Pride and Prejudice)
Pride and Prejudice
Pride and Prejudice is a novel by the English author Jane Austen, first published on 28 January 1813 by Thomas Egerton of London. Austen began writing it in 1796 under the working title First Impressions, completed the first draft in the summer of 1797, and later revised it before publication. It was her third completed novel and the second to appear in print, following Sense and Sensibility. The novel is set in the English countryside of Hertfordshire and Kent during the late eighteenth and early nineteenth centuries, and it follows the Bennet family: Mr and Mrs Bennet and their five daughters, Jane, Elizabeth, Mary, Kitty and Lydia. Because the family estate is entailed to a distant male cousin, Mr Collins, Mrs Bennet is determined to see her daughters married well.

[P4] (from Who Wrote Pride and Prejudice? Author Jane Austen Explained)
Who wrote the classic novel 'Pride and Prejudice'?
Few opening lines in English literature carry as much quiet electricity as "It is a truth universally acknowledged, that a single man in possession of a good fortune, must be in want of a wife." That sentence, laced with irony and social observation, has echoed through more than two centuries of reading, adaptation, and cultural conversation. The novel it belongs to, Pride and Prejudice, was written by Jane Austen and first published in January 1813. Understanding the author behind this work means stepping into the world of Regency England, a rural parsonage, and a young woman whose sharp wit reshaped the trajectory of the novel as a literary form.
TL;DR: Pride and Prejudice was written by Jane Austen and published in 1813. Austen composed the story during her years in Hampshire, England, drawing on keen social observation and a gift for ironic prose. The novel remains one of the most widely read and adapted works in the English language.

[P5] (from Pride and Prejudice by Jane Austen | History, Plot & Facts - Jane Austen articles and blog)
How Was the Novel Received?
The novel was well received, with three favourable reviews in the first months following publication. Jan Fergus calls it "her most popular novel, both with the public and with her family and friends", and quotes David Gilson's A Bibliography of Jane Austen (Clarendon, 1982), where it is stated that Pride and Prejudice was referred to as "the fashionable novel" by Anne Isabella Milbanke, later to be the wife of Lord Byron. However, others did not agree. Charlotte Brontë wrote to noted critic and reviewer George Henry Lewes after reading his review published in Fraser's Magazine in 1847. He had praised Jane Austen's work and declared that he
"...would rather have written Pride and Prejudice, or Tom Jones, than any of the Waverley Novels".

[P6] (from Pride and Prejudice | Jane Austen's House)
Pride and Prejudice
Jane Austen’s second published novel was Pride & Prejudice. Set amongst the landed gentry in the South of England, it explores contemporary anxiety around courtship, reputation and social expectations for women. The story centres on the Bennet family, whose five unmarried daughters are not in line to inherit their family estate and must therefore marry to secure their livelihoods. The heroine, Elizabeth Bennet, champions the importance of marrying for mutual love and respect, rather than for wealth or status, although in the end she manages to achieve both in her own marriage to Mr Darcy.
Jane first drafted the novel in 1796 in Steventon following a visit to Rowling, her brother Edward’s home in Kent. At this time the novel was called First Impressions. Jane extensively revised her manuscript from 1811-1812 in Chawton, at which time she also gave it a new title, Pride & Prejudice.
After the success of Sense & Sensibility, Egerton agreed to publish Pride & Prejudice at his own risk (rather than on commission), by purchasing the copyright. Jane had wished for £150 but accepted the negotiated £110. Pride & Prejudice was published in January 1813; building on her previous success, the title page described the novel as being ‘By the Author of “Sense & Sensibility”’. The first edition sold out quickly, followed by a second edition later that year and a third in 1817. Since Egerton had purchased the copyright, he profited from these sales whilst Jane did not.
 
First edition of Pride & Prejudice in three volumes, from the Museum’s collection
 
Title page of the first edition of Pride & Prejudice, from the Museum’s collection

[P7] (from Pride and Prejudice and Zombies - Wikipedia)
Pride and Prejudice and Zombies is a 2009 parody novel by Seth Grahame-Smith. It is a mashup[1] combining Jane Austen's classic 1813 novel Pride and Prejudice with elements of modern zombie fiction, crediting Austen as co-author. It was published in April 2009 by Quirk Books and in October 2009 a Deluxe Edition was released, containing full-color images and additional zombie scenes.[2] The novel was adapted into a 2016 film starring Lily James and Sam Riley.
Background
[edit]
Quirk Books editor Jason Rekulak developed the idea for Pride and Prejudice and Zombies after comparing a list of "popular fanboy characters like ninjas, pirates, zombies, and monkeys" with a list of public domain book titles such as War and Peace, Crime and Punishment, and Wuthering Heights.[3][4] He turned the project over to writer Seth Grahame-Smith.[5]

[P8] (from Who Wrote Pride and Prejudice? Author Jane Austen Explained)
Austen's influence extends well beyond the boundaries of literary fiction. Her narrative techniques informed generations of novelists, from George Eliot to Zadie Smith. Her thematic concerns with social performance, economic pressure, and the gap between appearance and reality resonate in contemporary storytelling across media. To ask who wrote Pride and Prejudice is to open a door into one of the richest literary legacies in the Western canon, one that began in a Hampshire parsonage with a young woman, a pen, and an uncommonly sharp eye.
Key takeaways
- Pride and Prejudice was written by Jane Austen and first published in January 1813 by Thomas Egerton in London.
- Austen originally drafted the novel around 1796 under the title First Impressions and revised it significantly before publication.

````

## Errors and warnings

(none)

# exp-mrna

**Question:** How do mRNA vaccines work?

Category: explain · as_of: - · mode rounds, budget standard
The system assumes you cache the prompt and schema where you host the model. Tokens: 1678 of question material; fixed apart, not in that count: system prompt 552 + schema 1782 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)).
Model requests stopped before sending: 1. Seconds: 23.6.

## Queries

1. How do mRNA vaccines work?
2. mRNA vaccines work

## Search calls

| provider | query | outcome | results | seconds | error |
|---|---|---|---|---|---|
| tavily | mRNA vaccines work | HTTPStatusError |  | 0.469 | Client error '432 ' for url 'https://api.tavily.com/search' For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432 |
| tavily | How do mRNA vaccines work? | HTTPStatusError |  | 0.485 | Client error '432 ' for url 'https://api.tavily.com/search' For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432 |
| exa | How do mRNA vaccines work? | results | 6 | 1.0 |  |
| exa | mRNA vaccines work | results | 6 | 1.063 |  |
| jina | How do mRNA vaccines work? | results | 6 | 2.344 |  |
| jina | mRNA vaccines work | results | 6 | 4.328 |  |
| wikipedia | How do mRNA vaccines work? | results | 6 | 12.453 |  |
| wikipedia | mRNA vaccines work | results | 6 | 18.266 |  |

Retries after rate limits: 0.

## Pages picked

| rank | verdict | site | title | note | url |
|---|---|---|---|---|---|
| 1 | read | medlineplus.gov | What are mRNA vaccines and how do they work?: MedlinePlus Genetics |  | https://medlineplus.gov/genetics/understanding/therapy/mrnavaccines/ |
| 2 | read | ukhsa.blog.gov.uk | What are mRNA vaccines and how do they work? – UK Health Security Agency |  | https://ukhsa.blog.gov.uk/2024/03/11/what-are-mrna-vaccines-and-how-do-they-work/ |
| 3 | read | my.clevelandclinic.org | mRNA Vaccines: What They Are & How They Work |  | https://my.clevelandclinic.org/health/treatments/21898-mrna-vaccines |
| 4 | read | en.wikipedia.org | MRNA vaccine |  | https://en.wikipedia.org/wiki/MRNA_vaccine |
| 5 | read | genome.gov | Understanding COVID-19 mRNA Vaccines |  | https://www.genome.gov/about-genomics/fact-sheets/Understanding-COVID-19-mRNA-Vaccines |
| 6 | not needed | en.wikipedia.org | COVID-19 vaccine |  | https://en.wikipedia.org/wiki/COVID-19_vaccine |
| 7 | blocked | cdc.gov | COVID-19 Vaccine Basics \| COVID-19 \| CDC | HTTP 403 | https://www.cdc.gov/covid/vaccines/how-they-work.html |

## Search results not picked

(none)

## Passages selected

Finding: error APIStatusError: Error code: 418 - round input dump: not sent to a model

### P1: Understanding COVID-19 mRNA Vaccines (179 words)

https://www.genome.gov/about-genomics/fact-sheets/Understanding-COVID-19-mRNA-Vaccines  

````text
How does an mRNA vaccine work?
mRNA acts as a cellular messenger. DNA, which is stored in a cell’s nucleus, encodes the genetic information for making proteins. mRNA transfers a copy of this genetic information outside of the nucleus, to a cell’s cytoplasm, where it is translated into amino acids by ribosomes and then folded into complete proteins. mRNA is a short-lived molecule, meaning it degrades easily and does not last long inside cells.
By injecting cells with a synthetic mRNA that encodes a viral spike protein, an mRNA vaccine can direct human cells to make a viral spike protein and evoke an immune response without a person ever having been exposed to the viral material.
These viral spike proteins, or antigens, normally coat the surface of the virus and are recognized by antibodies and other immune cells that prepare and protect the body against the virus. If a person is later exposed to the virus, antibodies and other parts of the immune system can recognize and attack the virus before it can infect healthy cells or cause illness.
````

### P2: mRNA vaccine - Wikipedia (112 words)

https://en.wikipedia.org/wiki/MRNA_vaccine  

````text
mRNA vaccine


An mRNA vaccine is a type of vaccine that uses a copy of a molecule called messenger RNA (mRNA) to produce an immune response.[1] The vaccine delivers molecules of antigen-encoding mRNA into cells, which use the designed mRNA as a blueprint to build foreign protein that would normally be produced by a pathogen (such as a virus) or by a cancer cell. These protein molecules stimulate an adaptive immune response that teaches the body to identify and destroy the corresponding pathogen or cancer cells.[1] The mRNA is delivered by a co-formulation of the RNA encapsulated in lipid nanoparticles that protect the RNA strands and help their absorption into the cells.[2][3]
````

### P3: Understanding COVID-19 mRNA Vaccines (122 words)

https://www.genome.gov/about-genomics/fact-sheets/Understanding-COVID-19-mRNA-Vaccines  

````text
How are mRNA vaccines different from traditional vaccines?
Traditional vaccines work by giving a person either viral proteins or an inactivated or weakened version of a virus that triggers an immune response. mRNA vaccines do not contain viral material. Instead, these vaccines contain lipid or fat bubbles that surround a segment of mRNA, which provide cells with the instructions to make a certain viral protein.
 
Can mRNA vaccines change your DNA?
No. There is no risk of an mRNA vaccine changing your DNA because mRNA does not have the ability to alter DNA. Your cells constantly make their own mRNA. The synthetic mRNA in the vaccine acts like any other mRNA that your cells make.
 
Are FDA-approved mRNA vaccines safe and effective?
````

### P4: What are mRNA vaccines and how do they work?: MedlinePlus Genetics (144 words)

https://medlineplus.gov/genetics/understanding/therapy/mrnavaccines/  

````text
Vaccines help protect against disease by preparing the body’s immune system to recognize and fight foreign substances, such as bacteria, viruses, or other germs. There are several types of vaccines, which work in different ways to help the body recognize and defend against these germs. One specific type of vaccine, the mRNA vaccine, uses a molecule called messenger RNA (mRNA). mRNA is found in nearly all living things and is necessary for protein production.
mRNA vaccines contain a piece of mRNA that carries instructions for making a protein, or part of a protein, from a germ. mRNA vaccines do not contain the germ itself and cannot cause diseases. After vaccination, cells can use the mRNA to temporarily produce the germ protein. Cells then quickly break down and remove the mRNA. mRNA from vaccines does not enter the cell nucleus and does not alter DNA.
````

### P5: What Are mRNA Vaccines? (154 words)

https://my.clevelandclinic.org/health/treatments/21898-mrna-vaccines  

````text
The only mRNA vaccines currently available are to protect against COVID-19. They include:
Scientists are investigating other ways to use mRNA technology in vaccines for other infectious diseases and cancer.
MRNA — or messenger ribonucleic acid — is a molecule in your cells that copies instructions from your DNA and brings them to your ribosomes (protein-making structures in your cells). Your ribosomes use the instructions on mRNA to create proteins that make your body work.
The mRNA in vaccines carries the instructions for making a single part of a pathogen (germ) so that your immune system can recognize it. 
Like all vaccines, mRNA vaccines work by training your body to recognize and create tools to fight something harmful (like a virus). For COVID mRNA vaccines, they do this by giving your cells the mRNA instructions they need to make the spike protein — a unique, recognizable part of SARS-CoV-2 (the virus that causes COVID-19).
````

### P6: What Are mRNA Vaccines? (126 words)

https://my.clevelandclinic.org/health/treatments/21898-mrna-vaccines  

````text
An mRNA vaccine is a preventive treatment that trains your body to fight infectious diseases. Only COVID-19 vaccines currently use mRNA technology. They work by giving your body instructions to make a small part of the virus so your immune system can generate tools to fight an infection if it sees the virus again in the future.
Advertisement
Cleveland Clinic is a non-profit academic medical center. Advertising on our site helps support our mission. We do not endorse non-Cleveland Clinic products or services. Policy
Image content: This image is available to view online.
View image online (https://my.clevelandclinic.org/-/scassets/images/org/health/articles/21898-mrna-vaccine-2028301.jpg)
An mRNA vaccine is a preventive treatment that helps your body learn to fight diseases. A healthcare provider gives you the vaccine in a shot or series of shots.
````

### P7: mRNA vaccine - Wikipedia (151 words)

https://en.wikipedia.org/wiki/MRNA_vaccine  
Context: References

````text
- ↑ Goldman B (22 December 2020). "How do the new COVID-19 vaccines work?". Scope. Stanford Medicine. Archived from the original on 30 January 2021. Retrieved 28 January 2021.
- 1 2 3 4 5 6 7 Xu S, Yang K, Li R, Zhang L (September 2020). "mRNA Vaccine Era—Mechanisms, Drug Platform and Clinical Prospection". International Journal of Molecular Sciences. 21 (18): 6582. doi:10.3390/ijms21186582. PMC 7554980. PMID 32916818.
- ↑ Fiedler K, Lazzaro S, Lutz J, Rauch S, Heidenreich R (2016). "MRNA Cancer Vaccines". Current Strategies in Cancer Gene Therapy. Recent Results in Cancer Research. Fortschritte der Krebsforschung. Progres dans les Recherches Sur le Cancer. Vol. 209. pp. 61–85. doi:10.1007/978-3-319-42934-2_5. ISBN 978-3-319-42932-8. PMID 28101688.
- 1 2 Jackson NA, Kester KE, Casimiro D, Gurunathan S, DeRosa F (February 2020). "The promise of mRNA vaccines: a biotech and industrial perspective". npj Vaccines. 5 (1) 11. doi:10.1038/s41541-020-0159-8. ISSN 2059-0105. PMC 7000814. PMID 32047656.
````

### P8: What Are mRNA Vaccines? (121 words)

https://my.clevelandclinic.org/health/treatments/21898-mrna-vaccines  

````text
Ideally, your body responds to the protein by recognizing it as an invader. Your immune system creates tools — like antibodies — to fight an infection off more quickly the next time it sees the same protein.
Just like the mRNA your body produces for its own instructions, the mRNA from the vaccines breaks down in your body in a few days.
The difference between mRNA vaccines and traditional vaccines is how they get your immune system to recognize a virus. Other vaccines use a deactivated (“killed”) virus, a weakened virus, or parts of the virus (protein subunit). MRNA vaccines don’t use any parts of a virus, but instead give your body instructions to make a recognizable part of the virus.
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
How do mRNA vaccines work?

ANSWER SO FAR:
(none yet)

FACTS ALREADY VERIFIED:
(none yet)

PASSAGES:
[P1] (from Understanding COVID-19 mRNA Vaccines)
How does an mRNA vaccine work?
mRNA acts as a cellular messenger. DNA, which is stored in a cell’s nucleus, encodes the genetic information for making proteins. mRNA transfers a copy of this genetic information outside of the nucleus, to a cell’s cytoplasm, where it is translated into amino acids by ribosomes and then folded into complete proteins. mRNA is a short-lived molecule, meaning it degrades easily and does not last long inside cells.
By injecting cells with a synthetic mRNA that encodes a viral spike protein, an mRNA vaccine can direct human cells to make a viral spike protein and evoke an immune response without a person ever having been exposed to the viral material.
These viral spike proteins, or antigens, normally coat the surface of the virus and are recognized by antibodies and other immune cells that prepare and protect the body against the virus. If a person is later exposed to the virus, antibodies and other parts of the immune system can recognize and attack the virus before it can infect healthy cells or cause illness.

[P2] (from mRNA vaccine - Wikipedia)
mRNA vaccine


An mRNA vaccine is a type of vaccine that uses a copy of a molecule called messenger RNA (mRNA) to produce an immune response.[1] The vaccine delivers molecules of antigen-encoding mRNA into cells, which use the designed mRNA as a blueprint to build foreign protein that would normally be produced by a pathogen (such as a virus) or by a cancer cell. These protein molecules stimulate an adaptive immune response that teaches the body to identify and destroy the corresponding pathogen or cancer cells.[1] The mRNA is delivered by a co-formulation of the RNA encapsulated in lipid nanoparticles that protect the RNA strands and help their absorption into the cells.[2][3]

[P3] (from Understanding COVID-19 mRNA Vaccines)
How are mRNA vaccines different from traditional vaccines?
Traditional vaccines work by giving a person either viral proteins or an inactivated or weakened version of a virus that triggers an immune response. mRNA vaccines do not contain viral material. Instead, these vaccines contain lipid or fat bubbles that surround a segment of mRNA, which provide cells with the instructions to make a certain viral protein.
 
Can mRNA vaccines change your DNA?
No. There is no risk of an mRNA vaccine changing your DNA because mRNA does not have the ability to alter DNA. Your cells constantly make their own mRNA. The synthetic mRNA in the vaccine acts like any other mRNA that your cells make.
 
Are FDA-approved mRNA vaccines safe and effective?

[P4] (from What are mRNA vaccines and how do they work?: MedlinePlus Genetics)
Vaccines help protect against disease by preparing the body’s immune system to recognize and fight foreign substances, such as bacteria, viruses, or other germs. There are several types of vaccines, which work in different ways to help the body recognize and defend against these germs. One specific type of vaccine, the mRNA vaccine, uses a molecule called messenger RNA (mRNA). mRNA is found in nearly all living things and is necessary for protein production.
mRNA vaccines contain a piece of mRNA that carries instructions for making a protein, or part of a protein, from a germ. mRNA vaccines do not contain the germ itself and cannot cause diseases. After vaccination, cells can use the mRNA to temporarily produce the germ protein. Cells then quickly break down and remove the mRNA. mRNA from vaccines does not enter the cell nucleus and does not alter DNA.

[P5] (from What Are mRNA Vaccines?)
The only mRNA vaccines currently available are to protect against COVID-19. They include:
Scientists are investigating other ways to use mRNA technology in vaccines for other infectious diseases and cancer.
MRNA — or messenger ribonucleic acid — is a molecule in your cells that copies instructions from your DNA and brings them to your ribosomes (protein-making structures in your cells). Your ribosomes use the instructions on mRNA to create proteins that make your body work.
The mRNA in vaccines carries the instructions for making a single part of a pathogen (germ) so that your immune system can recognize it. 
Like all vaccines, mRNA vaccines work by training your body to recognize and create tools to fight something harmful (like a virus). For COVID mRNA vaccines, they do this by giving your cells the mRNA instructions they need to make the spike protein — a unique, recognizable part of SARS-CoV-2 (the virus that causes COVID-19).

[P6] (from What Are mRNA Vaccines?)
An mRNA vaccine is a preventive treatment that trains your body to fight infectious diseases. Only COVID-19 vaccines currently use mRNA technology. They work by giving your body instructions to make a small part of the virus so your immune system can generate tools to fight an infection if it sees the virus again in the future.
Advertisement
Cleveland Clinic is a non-profit academic medical center. Advertising on our site helps support our mission. We do not endorse non-Cleveland Clinic products or services. Policy
Image content: This image is available to view online.
View image online (https://my.clevelandclinic.org/-/scassets/images/org/health/articles/21898-mrna-vaccine-2028301.jpg)
An mRNA vaccine is a preventive treatment that helps your body learn to fight diseases. A healthcare provider gives you the vaccine in a shot or series of shots.

[P7] (from mRNA vaccine - Wikipedia; References)
- ↑ Goldman B (22 December 2020). "How do the new COVID-19 vaccines work?". Scope. Stanford Medicine. Archived from the original on 30 January 2021. Retrieved 28 January 2021.
- 1 2 3 4 5 6 7 Xu S, Yang K, Li R, Zhang L (September 2020). "mRNA Vaccine Era—Mechanisms, Drug Platform and Clinical Prospection". International Journal of Molecular Sciences. 21 (18): 6582. doi:10.3390/ijms21186582. PMC 7554980. PMID 32916818.
- ↑ Fiedler K, Lazzaro S, Lutz J, Rauch S, Heidenreich R (2016). "MRNA Cancer Vaccines". Current Strategies in Cancer Gene Therapy. Recent Results in Cancer Research. Fortschritte der Krebsforschung. Progres dans les Recherches Sur le Cancer. Vol. 209. pp. 61–85. doi:10.1007/978-3-319-42934-2_5. ISBN 978-3-319-42932-8. PMID 28101688.
- 1 2 Jackson NA, Kester KE, Casimiro D, Gurunathan S, DeRosa F (February 2020). "The promise of mRNA vaccines: a biotech and industrial perspective". npj Vaccines. 5 (1) 11. doi:10.1038/s41541-020-0159-8. ISSN 2059-0105. PMC 7000814. PMID 32047656.

[P8] (from What Are mRNA Vaccines?)
Ideally, your body responds to the protein by recognizing it as an invader. Your immune system creates tools — like antibodies — to fight an infection off more quickly the next time it sees the same protein.
Just like the mRNA your body produces for its own instructions, the mRNA from the vaccines breaks down in your body in a few days.
The difference between mRNA vaccines and traditional vaccines is how they get your immune system to recognize a virus. Other vaccines use a deactivated (“killed”) virus, a weakened virus, or parts of the virus (protein subunit). MRNA vaccines don’t use any parts of a virus, but instead give your body instructions to make a recognizable part of the virus.

````

## Errors and warnings

- search tavily (mRNA vaccines work): HTTPStatusError Client error '432 ' for url 'https://api.tavily.com/search'
For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432
- search tavily (How do mRNA vaccines work?): HTTPStatusError Client error '432 ' for url 'https://api.tavily.com/search'
For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432

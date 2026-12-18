# exp-crispr

**Question:** What is CRISPR-Cas9 and how does it edit genes?

Category: explain · as_of: - · mode rounds, budget standard
The system assumes you cache the prompt and schema where you host the model. Tokens: 1584 of question material; fixed apart, not in that count: system prompt 552 + schema 1782 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)).
Model requests stopped before sending: 1. Seconds: 15.9.

## Queries

1. What is CRISPR-Cas9 and how does it edit genes?
2. CRISPR-Cas9 edit genes

## Search calls

| provider | query | outcome | results | seconds | error |
|---|---|---|---|---|---|
| tavily | CRISPR-Cas9 edit genes | HTTPStatusError |  | 0.609 | Client error '432 ' for url 'https://api.tavily.com/search' For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432 |
| tavily | What is CRISPR-Cas9 and how does it edit genes? | HTTPStatusError |  | 0.641 | Client error '432 ' for url 'https://api.tavily.com/search' For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432 |
| exa | What is CRISPR-Cas9 and how does it edit genes? | results | 6 | 1.063 |  |
| exa | CRISPR-Cas9 edit genes | results | 6 | 1.438 |  |
| jina | What is CRISPR-Cas9 and how does it edit genes? | results | 6 | 2.578 |  |
| jina | CRISPR-Cas9 edit genes | results | 6 | 2.688 |  |
| wikipedia | What is CRISPR-Cas9 and how does it edit genes? | results | 6 | 4.438 |  |
| wikipedia | CRISPR-Cas9 edit genes | results | 6 | 10.578 |  |

Retries after rate limits: 0.

## Pages picked

| rank | verdict | site | title | note | url |
|---|---|---|---|---|---|
| 1 | read | crisprtx.com | Gene Editing |  | https://crisprtx.com/gene-editing |
| 2 | read | en.wikipedia.org | CRISPR gene editing |  | https://en.wikipedia.org/wiki/CRISPR_gene_editing |
| 3 | read | pmc.ncbi.nlm.nih.gov | What is CRISPR/Cas9? - PMC - NIH |  | https://pmc.ncbi.nlm.nih.gov/articles/PMC4975809/ |
| 4 | read | medlineplus.gov | What are genome editing and CRISPR-Cas9? |  | https://medlineplus.gov/genetics/understanding/genomicresearch/genomeediting/ |
| 5 | read | innovativegenomics.org | What is CRISPR? - Innovative Genomics Institute (IGI) |  | https://innovativegenomics.org/what-is-crispr/ |
| 6 | read | nigms.nih.gov | What Is CRISPR? \| National Institute of General Medical Sciences |  | https://nigms.nih.gov/biobeat/2024/10/what-is-crispr |
| 7 | read | genome.gov | How Does Genome Editing Work? |  | https://www.genome.gov/about-genomics/policy-issues/Genome-Editing/How-genome-editing-works |

## Search results not picked

(none)

## Passages selected

Finding: error APIStatusError: Error code: 418 - round input dump: not sent to a model

### P1: CRISPR gene editing - Wikipedia (85 words)

https://en.wikipedia.org/wiki/CRISPR_gene_editing  

````text
CRISPR gene editing (/ˈkrɪspər/; (an abbreviation for "clustered regularly interspaced short palindromic repeats") is a genetic engineering technique in molecular biology by which the genomes of living organisms may be modified. It is based on a simplified version of the bacterial CRISPR-Cas9 antiviral defense system. By delivering the Cas9 nuclease complexed with a synthetic guide RNA (gRNA) into a cell, the cell's genome can be cut at a desired location, allowing existing genes to be removed or new ones added in vivo ("within the living").[1]
````

### P2: What is CRISPR/Cas9? (44 words)

https://pmc.ncbi.nlm.nih.gov/articles/PMC4975809/  

````text
Overview of CRISPR/Cas9
CRISPR/Cas9 is a gene-editing technology which involves two essential components: a guide RNA to match a desired target gene, and Cas9 (CRISPR-associated protein 9)—an endonuclease which causes a double-stranded DNA break, allowing modifications to the genome (see figure 1).
Figure 1.
````

### P3: Gene Editing (136 words)

https://crisprtx.com/gene-editing  

````text
Gene Editing
CRISPR/Cas9 – a revolutionary gene-editing technology that can be used to modify or correct precise regions of our DNA to treat serious diseases
Dr. Emmanuelle Charpentier, one of our scientific founders, co-invented CRISPR/Cas9 gene editing. She and her collaborator, Dr. Jennifer Doudna, won a Nobel Prize for this groundbreaking work. As a gene-editing tool, CRISPR/Cas9 has revolutionized biomedical research and enabled medical breakthroughs.
CRISPR/Cas9 edits genes by precisely cutting DNA and then harnessing natural DNA repair processes to modify the gene in the desired manner. The system has two components: the Cas9 enzyme and a guide RNA.
 
CRISPR Lexicon
- CRISPR: “Clustered Regularly Interspaced Short Palindromic Repeats” of genetic information that some bacteria use as part of an antiviral system and that Dr. Charpentier and others discovered how to use as a gene-editing tool
````

### P4: What is CRISPR/Cas9? (191 words)

https://pmc.ncbi.nlm.nih.gov/articles/PMC4975809/  

````text
Introduction
Clustered regularly interspaced palindromic repeats (CRISPR)/Cas9 is a gene-editing technology causing a major upheaval in biomedical research. It makes it possible to correct errors in the genome and turn on or off genes in cells and organisms quickly, cheaply and with relative ease. It has a number of laboratory applications including rapid generation of cellular and animal models, functional genomic screens and live imaging of the cellular genome.1 It has already been demonstrated that it can be used to repair defective DNA in mice curing them of genetic disorders,2 and it has been reported that human embryos can be similarly modified.3 Other potential clinical applications include gene therapy, treating infectious diseases such as HIV and engineering autologous patient material to treat cancer and other diseases. In this review we will give an overview of CRISPR/Cas9 with an emphasis on how it may impact on the specialty of paediatrics. Although it is likely to have a significant effect on paediatrics through its impact in the laboratory, here we will concentrate on its potential clinical applications. We will also describe some of the difficulties and ethical controversies associated with this novel technology.
````

### P5: What are genome editing and CRISPR-Cas9?: MedlinePlus Genetics (94 words)

https://medlineplus.gov/genetics/understanding/genomicresearch/genomeediting/  

````text
Genome editing (also called gene editing) is a group of technologies that give scientists the ability to change an organism's DNA. These technologies allow genetic material to be added, removed, or altered at particular locations in the genome. Several approaches to genome editing have been developed. A well-known one is called CRISPR-Cas9, which is short for clustered regularly interspaced short palindromic repeats and CRISPR-associated protein 9. The CRISPR-Cas9 system has generated a lot of excitement in the scientific community because it is faster, cheaper, more accurate, and more efficient than other genome editing methods.
````

### P6: What is CRISPR? (143 words)

https://innovativegenomics.org/what-is-crispr/  

````text
What is CRISPR?
What is CRISPR?
CRISPR genome editing — or CRISPR, for short — is biotechnology tool that scientists can use to make changes to DNA at precise locations in the genome. This is known as gene editing or genome editing. CRISPR genome editing can be used to study and change traits in almost any kind of organism, including humans, other animals, plants, fungi, and microbes.
This powerful tool has already been used to create the Casgevy therapy for sickle cell disease and the first personalized therapy for a baby born with a rare genetic disease. Many more CRISPR therapies are being tested in clinical trials for conditions ranging from cancer to lupus to HIV. CRISPR is also being used to improve plant and animal agriculture, develop new approaches to stopping and adapting to climate change, and study fundamental questions of biology.
````

### P7: Gene Editing (136 words)

https://crisprtx.com/gene-editing  
Context: CRISPR Lexicon

````text
- Cas9: a CRISPR-associated (Cas) endonuclease, or enzyme, that acts as “molecular scissors” to cut DNA at a location specified by a guide RNA
- Guide RNA (gRNA): a type of ribonucleic acid (RNA) molecule that binds to Cas9 and specifies, based on the sequence of the gRNA, the location at which Cas9 will cut DNA
A variety of genetic edits can be performed with CRISPR/Cas9, including:
CRISPR/Cas9 Gene Editing
DISRUPT

CRISPR/Cas9 can make a single cut using one guide RNA; the cut is then repaired through natural processes, which can result in the addition or deletion of base pairs, leading to gene inactivation.
DELETE

A segment of DNA can be removed by using two guide RNAs that target separate sites; after cleavage the two separate ends are joined together while the intervening sequence is removed.
````

### P8: What is CRISPR/Cas9? (203 words)

https://pmc.ncbi.nlm.nih.gov/articles/PMC4975809/  

````text
The CRISPR/Cas9 system.1 Clustered regularly interspaced palindromic repeats (CRISPR) refers to sequences in the bacterial genome. They afford protection against invading viruses, when combined with a series of CRISPR-associated (Cas) proteins. Cas9, one of the associated proteins, is an endonuclease that cuts both strands of DNA. Cas9 is directed to its target by a section of RNA. This can be synthesised as a single strand called a synthetic single guide RNA (sgRNA); the section of RNA which binds to the genomic DNA is 18–20 nucleotides. In order to cut, a specific sequence of DNA of between 2 and 5 nucleotides (the exact sequence depends upon the bacteria which produces the Cas9) must lie at the 3’ end of the guide RNA: this is called the protospacer adjacent motif (PAM). Repair after the DNA cut may occur via two pathways: non-homologous end joining, typically leading to a random insertion/deletion of DNA, or homology directed repair where a homologous piece of DNA is used as a repair template. It is the latter which allows precise genome editing: the homologous section of DNA with the required sequence change may be delivered with the Cas9 nuclease and sgRNA, theoretically allowing changes as precise as a single base-pair.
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
What is CRISPR-Cas9 and how does it edit genes?

ANSWER SO FAR:
(none yet)

FACTS ALREADY VERIFIED:
(none yet)

PASSAGES:
[P1] (from CRISPR gene editing - Wikipedia)
CRISPR gene editing (/ˈkrɪspər/; (an abbreviation for "clustered regularly interspaced short palindromic repeats") is a genetic engineering technique in molecular biology by which the genomes of living organisms may be modified. It is based on a simplified version of the bacterial CRISPR-Cas9 antiviral defense system. By delivering the Cas9 nuclease complexed with a synthetic guide RNA (gRNA) into a cell, the cell's genome can be cut at a desired location, allowing existing genes to be removed or new ones added in vivo ("within the living").[1]

[P2] (from What is CRISPR/Cas9?)
Overview of CRISPR/Cas9
CRISPR/Cas9 is a gene-editing technology which involves two essential components: a guide RNA to match a desired target gene, and Cas9 (CRISPR-associated protein 9)—an endonuclease which causes a double-stranded DNA break, allowing modifications to the genome (see figure 1).
Figure 1.

[P3] (from Gene Editing)
Gene Editing
CRISPR/Cas9 – a revolutionary gene-editing technology that can be used to modify or correct precise regions of our DNA to treat serious diseases
Dr. Emmanuelle Charpentier, one of our scientific founders, co-invented CRISPR/Cas9 gene editing. She and her collaborator, Dr. Jennifer Doudna, won a Nobel Prize for this groundbreaking work. As a gene-editing tool, CRISPR/Cas9 has revolutionized biomedical research and enabled medical breakthroughs.
CRISPR/Cas9 edits genes by precisely cutting DNA and then harnessing natural DNA repair processes to modify the gene in the desired manner. The system has two components: the Cas9 enzyme and a guide RNA.
 
CRISPR Lexicon
- CRISPR: “Clustered Regularly Interspaced Short Palindromic Repeats” of genetic information that some bacteria use as part of an antiviral system and that Dr. Charpentier and others discovered how to use as a gene-editing tool

[P4] (from What is CRISPR/Cas9?)
Introduction
Clustered regularly interspaced palindromic repeats (CRISPR)/Cas9 is a gene-editing technology causing a major upheaval in biomedical research. It makes it possible to correct errors in the genome and turn on or off genes in cells and organisms quickly, cheaply and with relative ease. It has a number of laboratory applications including rapid generation of cellular and animal models, functional genomic screens and live imaging of the cellular genome.1 It has already been demonstrated that it can be used to repair defective DNA in mice curing them of genetic disorders,2 and it has been reported that human embryos can be similarly modified.3 Other potential clinical applications include gene therapy, treating infectious diseases such as HIV and engineering autologous patient material to treat cancer and other diseases. In this review we will give an overview of CRISPR/Cas9 with an emphasis on how it may impact on the specialty of paediatrics. Although it is likely to have a significant effect on paediatrics through its impact in the laboratory, here we will concentrate on its potential clinical applications. We will also describe some of the difficulties and ethical controversies associated with this novel technology.

[P5] (from What are genome editing and CRISPR-Cas9?: MedlinePlus Genetics)
Genome editing (also called gene editing) is a group of technologies that give scientists the ability to change an organism's DNA. These technologies allow genetic material to be added, removed, or altered at particular locations in the genome. Several approaches to genome editing have been developed. A well-known one is called CRISPR-Cas9, which is short for clustered regularly interspaced short palindromic repeats and CRISPR-associated protein 9. The CRISPR-Cas9 system has generated a lot of excitement in the scientific community because it is faster, cheaper, more accurate, and more efficient than other genome editing methods.

[P6] (from What is CRISPR?)
What is CRISPR?
What is CRISPR?
CRISPR genome editing — or CRISPR, for short — is biotechnology tool that scientists can use to make changes to DNA at precise locations in the genome. This is known as gene editing or genome editing. CRISPR genome editing can be used to study and change traits in almost any kind of organism, including humans, other animals, plants, fungi, and microbes.
This powerful tool has already been used to create the Casgevy therapy for sickle cell disease and the first personalized therapy for a baby born with a rare genetic disease. Many more CRISPR therapies are being tested in clinical trials for conditions ranging from cancer to lupus to HIV. CRISPR is also being used to improve plant and animal agriculture, develop new approaches to stopping and adapting to climate change, and study fundamental questions of biology.

[P7] (from Gene Editing; CRISPR Lexicon)
- Cas9: a CRISPR-associated (Cas) endonuclease, or enzyme, that acts as “molecular scissors” to cut DNA at a location specified by a guide RNA
- Guide RNA (gRNA): a type of ribonucleic acid (RNA) molecule that binds to Cas9 and specifies, based on the sequence of the gRNA, the location at which Cas9 will cut DNA
A variety of genetic edits can be performed with CRISPR/Cas9, including:
CRISPR/Cas9 Gene Editing
DISRUPT

CRISPR/Cas9 can make a single cut using one guide RNA; the cut is then repaired through natural processes, which can result in the addition or deletion of base pairs, leading to gene inactivation.
DELETE

A segment of DNA can be removed by using two guide RNAs that target separate sites; after cleavage the two separate ends are joined together while the intervening sequence is removed.

[P8] (from What is CRISPR/Cas9?)
The CRISPR/Cas9 system.1 Clustered regularly interspaced palindromic repeats (CRISPR) refers to sequences in the bacterial genome. They afford protection against invading viruses, when combined with a series of CRISPR-associated (Cas) proteins. Cas9, one of the associated proteins, is an endonuclease that cuts both strands of DNA. Cas9 is directed to its target by a section of RNA. This can be synthesised as a single strand called a synthetic single guide RNA (sgRNA); the section of RNA which binds to the genomic DNA is 18–20 nucleotides. In order to cut, a specific sequence of DNA of between 2 and 5 nucleotides (the exact sequence depends upon the bacteria which produces the Cas9) must lie at the 3’ end of the guide RNA: this is called the protospacer adjacent motif (PAM). Repair after the DNA cut may occur via two pathways: non-homologous end joining, typically leading to a random insertion/deletion of DNA, or homology directed repair where a homologous piece of DNA is used as a repair template. It is the latter which allows precise genome editing: the homologous section of DNA with the required sequence change may be delivered with the Cas9 nuclease and sgRNA, theoretically allowing changes as precise as a single base-pair.

````

## Errors and warnings

- search tavily (CRISPR-Cas9 edit genes): HTTPStatusError Client error '432 ' for url 'https://api.tavily.com/search'
For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432
- search tavily (What is CRISPR-Cas9 and how does it edit genes?): HTTPStatusError Client error '432 ' for url 'https://api.tavily.com/search'
For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432

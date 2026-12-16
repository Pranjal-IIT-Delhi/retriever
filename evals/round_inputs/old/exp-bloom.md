# exp-bloom

**Question:** How does a Bloom filter work, and why can it give false positives?

Category: explain · as_of: - · mode rounds, budget standard
Input tokens: 2084 (system 552, user 1532; tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)). Schema in the request: 1782 tokens.
Model requests stopped before sending: 1. Seconds: 7.9.

## Queries

1. How does a Bloom filter work, and why can it give false positives?
2. Bloom filter work give false positives

## Search calls

| provider | query | outcome | results | seconds | error |
|---|---|---|---|---|---|
| wikipedia | Bloom filter work give false positives | results | 6 | 1.0 |  |
| wikipedia | How does a Bloom filter work, and why can it give false positives? | results | 6 | 1.5 |  |
| tavily | Bloom filter work give false positives | results | 6 | 1.656 |  |
| exa | Bloom filter work give false positives | results | 6 | 1.75 |  |
| exa | How does a Bloom filter work, and why can it give false positives? | results | 6 | 1.813 |  |
| tavily | How does a Bloom filter work, and why can it give false positives? | results | 6 | 2.063 |  |
| jina | Bloom filter work give false positives | results | 6 | 2.875 |  |
| jina | How does a Bloom filter work, and why can it give false positives? | results | 6 | 3.297 |  |

Retries after rate limits: 0.

## Pages picked

| rank | verdict | site | title | note | url |
|---|---|---|---|---|---|
| 1 | read | singhajit.com | How Bloom Filters Work - Ajit Singh |  | https://singhajit.com/data-structures/bloom-filter |
| 2 | read | freecodecamp.org | How a Bloom Filter Works: Build One From Scratch in Python |  | https://www.freecodecamp.org/news/how-bloom-filters-work-build-one-from-scratch-python |
| 3 | read | linkedin.com | Bloom Filter Explained |  | https://www.linkedin.com/pulse/bloom-filter-explained-yeshwanth-n-xk5cc |
| 4 | read | designgurus.io | How Can a Bloom Filter Reduce Cache or Database Load? |  | https://www.designgurus.io/course-play/grokking-scalable-systems-for-interviews/doc/how-can-a-bloom-filter-reduce-cache-or-database-load |
| 5 | read | medium.com | Medium |  | https://medium.com/@sanjeets1900/bloom-filter-demistified-what-and-hows-db55464c2ae0 |
| 6 | read | en.wikipedia.org | Bloom filter |  | https://en.wikipedia.org/wiki/Bloom_filter |
| 7 | read | tsapps.nist.gov | A New Analysis of the False-Positive Rate of a Bloom Filter |  | https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=903775 |
| 8 | read | en.wikipedia.org | Bloom filters in bioinformatics |  | https://en.wikipedia.org/wiki/Bloom_filters_in_bioinformatics |
| 9 | not needed | cs.umd.edu | CMSC 420: Lecture 20 Bloom Filters |  | https://www.cs.umd.edu/class/spring2023/cmsc420-0201/Lects/lect20-bloom.pdf |
| 10 | not needed | cs.rpi.edu | Randomized Algorithms - Bloom filters: checking membership with tiny memory |  | https://cs.rpi.edu/~gittea/old-site/teaching/fall2026/randalg/files/lecture9-handout.pdf |

## Search results not picked

(none)

## Passages selected

Finding: error APIStatusError: Error code: 418 - round input dump: not sent to a model

### P1: How Can a Bloom Filter Reduce Cache or Database Load? (72 words)

https://www.designgurus.io/course-play/grokking-scalable-systems-for-interviews/doc/how-can-a-bloom-filter-reduce-cache-or-database-load  

````text
However, because it’s probabilistic, it may occasionally wrongly report that an element is present (a false positive), though it will never miss an element that was actually added (no false negatives).
This trade-off of accuracy for efficiency is what gives Bloom filters their power in large-scale systems.
How Bloom Filters Work (Overview)
A Bloom filter works by hashing each item multiple times and marking bits in an array that record set membership:
````

### P2: A New Analysis of the False-Positive Rate of a Bloom Filter (125 words)

https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=903775  

````text
An object is tested for set membership by inputting it to the same group of k hash functions. If all k generated array 
positions are set to 1, then the object is probably a member. Non-member objects may coincidentally map to set bit 
positions in the Bloom filter array, thus false positives are possible. False negatives are not possible. The probability 
of a false positive – or false positive rate – of a Bloom filter is a function of the randomness of the values generated 
by the hash functions and of m, n, and k (n is the number of objects mapped into the Bloom filter). Given the 
widespread application of Bloom filters, a thorough and correct understanding of the false positive rate is needed.
````

### P3: Bloom Filter Demistified: What and How’s (143 words)

https://medium.com/@sanjeets1900/bloom-filter-demistified-what-and-hows-db55464c2ae0  

````text
When sould we use bloom filter?
- Space efficiency is crucial.
- Quick lookups are needed.
- Some probability of false positives is tolerable.
- But false negatives are not acceptable.
How Does a Bloom Filter Work?
- Initialization: A Bloom filter starts with a bit array whose all elements are initialized to zeros. 
The size of the array is determined by the expected number of elements and the desired false positive rate (more on this later).
- Hash Functions: It uses multiple independent hash functions. These hash functions produce multiple indices, those indices are used to insert a number in the bit array at the position of indices.
- Insertion: For each element that we want to search, each hash function gives an index in the bit array. Then we insert a value 1 at the position returned by each hash function.
````

### P4: Bloom filters in bioinformatics - Wikipedia (169 words)

https://en.wikipedia.org/wiki/Bloom_filters_in_bioinformatics  

````text
Bloom filters in bioinformatics
Bloom filters are space-efficient probabilistic data structures used to test whether an element is a part of a set. Bloom filters require much less space than other data structures for representing sets, however the downside of Bloom filters is that there is a false positive rate when querying the data structure. Since multiple elements may have the same hash values for a number of hash functions, then there is a probability that querying for a non-existent element may return a positive if another element with the same hash values has been added to the Bloom filter. Assuming that the hash function has equal probability of selecting any index of the Bloom filter, the false positive rate of querying a Bloom filter is a function of the number of bits, number of hash functions and number of elements of the Bloom filter. This allows the user to manage the risk of a getting a false positive by compromising on the space benefits of the Bloom filter.
````

### P5: A New Analysis of the False-Positive Rate of a Bloom Filter (140 words)

https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=903775  

````text
Bloom in his paper [1]. Second, we note that Bose et al. [2] showed that the classic well-known formula for the 
probability of false positives is incorrect. We note that both this classic formula and Bloom’s original result are 
incorrect, and we further correct and expand the analysis of Bose et al. 
2. FALSE POSITIVE RATE OF A BLOOM FILTER 
The false positive rate of a Bloom filter can be considered from an experimental point of view. First, consider an 
experiment that generates numTrials Bloom filters (for n ⋅ numTrials unique objects) and determines the mean 
number of bits set in the numTrials generated Bloom filters. The probability of false positive is then calculated using 
eq. (2). The false positive rate from this experiment matches that of eq. (1) for a given m, n, and k – that is, it
````

### P6: How a Bloom Filter Works: Build One From Scratch in Python (167 words)

https://www.freecodecamp.org/news/how-bloom-filters-work-build-one-from-scratch-python  

````text
bf = BloomFilter(size=200, num_hashes=4)
for i in range(100):
    bf.add(f"user-{i}")
# None of these were added, but some will sneak through as "present":
false_hits = sum(f"ghost-{i}" in bf for i in range(1000))
print(false_hits)  # a non-zero number: the false positive rate in action
The filter is never wrong in the other direction, though. Every user-i you added still returns True, because adding an item sets all of its bits, and those bits never get cleared. This is the one promise a Bloom filter always keeps:
- A "no" is always correct. No false negatives, ever.
- A "yes" might be wrong. False positives are possible.
That asymmetry is exactly what makes Bloom filters useful. A web browser can keep a Bloom filter of known-malicious URLs and check every link instantly. A "no" means the link is safe and needs no further work. A "yes" is rare and just triggers a slower, exact check against the real list. The filter turns most lookups into a couple of array reads.
````

### P7: Bloom Filter Explained (139 words)

https://www.linkedin.com/pulse/bloom-filter-explained-yeshwanth-n-xk5cc  

````text
However, these advantages come at the cost of accuracy, due to the possibility of false positives.
Disadvantages of Bloom Filters:
          
      
        
    False Positives: Bloom filters can mistakenly report that an element is in the set when it isn't (false positive). The rate of false positives can be reduced by using more space.
    No Deletion: Standard Bloom filters do not support the deletion of items. Once an item is added, it cannot be removed; this is known as the "monotonicity" property.
    No Enumeration: You cannot list all the items in a Bloom filter because it does not store them explicitly.
      
Inventor and History:
The Bloom filter was conceived by Burton Howard Bloom in 1970. He introduced this data structure in a paper titled "Space/Time Trade-offs in Hash Coding with Allowable Errors," which laid the foundation for its use in computer applications.
````

### P8: How Can a Bloom Filter Reduce Cache or Database Load? (147 words)

https://www.designgurus.io/course-play/grokking-scalable-systems-for-interviews/doc/how-can-a-bloom-filter-reduce-cache-or-database-load  

````text
0% completed
How Can a Bloom Filter Reduce Cache or Database Load?
On This Page
How Bloom Filters Work (Overview)
Advantages and Trade-offs
How Bloom Filters Reduce Database Load
How Bloom Filters Reduce Cache Load
Real-World Example and Impact
When to Use (and Not Use) Bloom Filters
What to Say in the Interview
The follow-ups you should expect
What loses points
Conclusion
A Bloom filter is a space-efficient probabilistic data structure that quickly tests whether an element is in a set, allowing fast membership checks with a tiny chance of false positives.
In simpler terms, a Bloom filter can tell you if an item is definitely not in a set or probably in the set. It uses a bit array (a row of bits, each 0 or 1) and multiple hash functions instead of storing full data. This design makes it very memory-efficient and fast for lookups.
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
How does a Bloom filter work, and why can it give false positives?

ANSWER SO FAR:
(none yet)

FACTS ALREADY VERIFIED:
(none yet)

PASSAGES:
[P1] (from How Can a Bloom Filter Reduce Cache or Database Load?)
However, because it’s probabilistic, it may occasionally wrongly report that an element is present (a false positive), though it will never miss an element that was actually added (no false negatives).
This trade-off of accuracy for efficiency is what gives Bloom filters their power in large-scale systems.
How Bloom Filters Work (Overview)
A Bloom filter works by hashing each item multiple times and marking bits in an array that record set membership:

[P2] (from A New Analysis of the False-Positive Rate of a Bloom Filter)
An object is tested for set membership by inputting it to the same group of k hash functions. If all k generated array 
positions are set to 1, then the object is probably a member. Non-member objects may coincidentally map to set bit 
positions in the Bloom filter array, thus false positives are possible. False negatives are not possible. The probability 
of a false positive – or false positive rate – of a Bloom filter is a function of the randomness of the values generated 
by the hash functions and of m, n, and k (n is the number of objects mapped into the Bloom filter). Given the 
widespread application of Bloom filters, a thorough and correct understanding of the false positive rate is needed.

[P3] (from Bloom Filter Demistified: What and How’s)
When sould we use bloom filter?
- Space efficiency is crucial.
- Quick lookups are needed.
- Some probability of false positives is tolerable.
- But false negatives are not acceptable.
How Does a Bloom Filter Work?
- Initialization: A Bloom filter starts with a bit array whose all elements are initialized to zeros. 
The size of the array is determined by the expected number of elements and the desired false positive rate (more on this later).
- Hash Functions: It uses multiple independent hash functions. These hash functions produce multiple indices, those indices are used to insert a number in the bit array at the position of indices.
- Insertion: For each element that we want to search, each hash function gives an index in the bit array. Then we insert a value 1 at the position returned by each hash function.

[P4] (from Bloom filters in bioinformatics - Wikipedia)
Bloom filters in bioinformatics
Bloom filters are space-efficient probabilistic data structures used to test whether an element is a part of a set. Bloom filters require much less space than other data structures for representing sets, however the downside of Bloom filters is that there is a false positive rate when querying the data structure. Since multiple elements may have the same hash values for a number of hash functions, then there is a probability that querying for a non-existent element may return a positive if another element with the same hash values has been added to the Bloom filter. Assuming that the hash function has equal probability of selecting any index of the Bloom filter, the false positive rate of querying a Bloom filter is a function of the number of bits, number of hash functions and number of elements of the Bloom filter. This allows the user to manage the risk of a getting a false positive by compromising on the space benefits of the Bloom filter.

[P5] (from A New Analysis of the False-Positive Rate of a Bloom Filter)
Bloom in his paper [1]. Second, we note that Bose et al. [2] showed that the classic well-known formula for the 
probability of false positives is incorrect. We note that both this classic formula and Bloom’s original result are 
incorrect, and we further correct and expand the analysis of Bose et al. 
2. FALSE POSITIVE RATE OF A BLOOM FILTER 
The false positive rate of a Bloom filter can be considered from an experimental point of view. First, consider an 
experiment that generates numTrials Bloom filters (for n ⋅ numTrials unique objects) and determines the mean 
number of bits set in the numTrials generated Bloom filters. The probability of false positive is then calculated using 
eq. (2). The false positive rate from this experiment matches that of eq. (1) for a given m, n, and k – that is, it

[P6] (from How a Bloom Filter Works: Build One From Scratch in Python)
bf = BloomFilter(size=200, num_hashes=4)
for i in range(100):
    bf.add(f"user-{i}")
# None of these were added, but some will sneak through as "present":
false_hits = sum(f"ghost-{i}" in bf for i in range(1000))
print(false_hits)  # a non-zero number: the false positive rate in action
The filter is never wrong in the other direction, though. Every user-i you added still returns True, because adding an item sets all of its bits, and those bits never get cleared. This is the one promise a Bloom filter always keeps:
- A "no" is always correct. No false negatives, ever.
- A "yes" might be wrong. False positives are possible.
That asymmetry is exactly what makes Bloom filters useful. A web browser can keep a Bloom filter of known-malicious URLs and check every link instantly. A "no" means the link is safe and needs no further work. A "yes" is rare and just triggers a slower, exact check against the real list. The filter turns most lookups into a couple of array reads.

[P7] (from Bloom Filter Explained)
However, these advantages come at the cost of accuracy, due to the possibility of false positives.
Disadvantages of Bloom Filters:
          
      
        
    False Positives: Bloom filters can mistakenly report that an element is in the set when it isn't (false positive). The rate of false positives can be reduced by using more space.
    No Deletion: Standard Bloom filters do not support the deletion of items. Once an item is added, it cannot be removed; this is known as the "monotonicity" property.
    No Enumeration: You cannot list all the items in a Bloom filter because it does not store them explicitly.
      
Inventor and History:
The Bloom filter was conceived by Burton Howard Bloom in 1970. He introduced this data structure in a paper titled "Space/Time Trade-offs in Hash Coding with Allowable Errors," which laid the foundation for its use in computer applications.

[P8] (from How Can a Bloom Filter Reduce Cache or Database Load?)
0% completed
How Can a Bloom Filter Reduce Cache or Database Load?
On This Page
How Bloom Filters Work (Overview)
Advantages and Trade-offs
How Bloom Filters Reduce Database Load
How Bloom Filters Reduce Cache Load
Real-World Example and Impact
When to Use (and Not Use) Bloom Filters
What to Say in the Interview
The follow-ups you should expect
What loses points
Conclusion
A Bloom filter is a space-efficient probabilistic data structure that quickly tests whether an element is in a set, allowing fast membership checks with a tiny chance of false positives.
In simpler terms, a Bloom filter can tell you if an item is definitely not in a set or probably in the set. It uses a bit array (a row of bits, each 0 or 1) and multiple hash functions instead of storing full data. This design makes it very memory-efficient and fast for lookups.

````

## Errors and warnings

(none)

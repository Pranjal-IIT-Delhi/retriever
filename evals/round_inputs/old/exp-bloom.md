# exp-bloom

**Question:** How does a Bloom filter work, and why can it give false positives?

Category: explain · as_of: - · mode rounds, budget standard
The system assumes you cache the prompt and schema where you host the model. Tokens: 1528 of question material; fixed apart, not in that count: system prompt 552 + schema 1782 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)).
Model requests stopped before sending: 1. Seconds: 15.2.

## Queries

1. How does a Bloom filter work, and why can it give false positives?
2. Bloom filter work give false positives

## Search calls

| provider | query | outcome | results | seconds | error |
|---|---|---|---|---|---|
| exa | Bloom filter work give false positives | results | 6 | 0.953 |  |
| wikipedia | Bloom filter work give false positives | results | 6 | 1.078 |  |
| tavily | Bloom filter work give false positives | results | 6 | 1.36 |  |
| wikipedia | How does a Bloom filter work, and why can it give false positives? | results | 6 | 1.578 |  |
| tavily | How does a Bloom filter work, and why can it give false positives? | results | 6 | 1.61 |  |
| exa | How does a Bloom filter work, and why can it give false positives? | results | 6 | 1.735 |  |
| jina | Bloom filter work give false positives | results | 6 | 2.25 |  |
| jina | How does a Bloom filter work, and why can it give false positives? | results | 6 | 5.922 |  |

Retries after rate limits: 0.

## Pages picked

| rank | verdict | site | title | note | url |
|---|---|---|---|---|---|
| 1 | read | singhajit.com | How Bloom Filters Work - Ajit Singh |  | https://singhajit.com/data-structures/bloom-filter |
| 2 | read | matthewswong.com | Bloom Filter Explained: Where It Fits in System Design |  | https://www.matthewswong.com/en/blog/bloom-filter-explained-system-design |
| 3 | read | dev.to | Probabilistic Data Structures in Go: Building and Benchmarking a Bloom Filter - DEV Community |  | https://dev.to/umangsinha12/probabilistic-data-structures-in-go-building-and-benchmarking-a-bloom-filter-5b4k |
| 4 | short | google.com | What is the point of Bloom's filter if its false positive rate ... | too short (102 characters) | https://www.google.com/goto?url=CAESsgEBxCJF12OuiELJAH8c0pgft_-Vv7o5i7cbUCRH8c5tJHUVo-zwjPjhCeEwE_lCS4t2XeeovW5RkXE-Jus0PtHgyMT7NenY_AosjLU5gKPRxADm_sohmHmqMwZRhzfYjkDm3uWgAaM9DBmLJsdKItBv0xSbTpN8Lp7trDnxGiJG9Me_m-4yQ-wn6S_PBOmZiW4jID9Q8XaVKQZ3W0YGFn4fknbXjfclHI8uhq7mFF7SsUlv&gsessionid=1TflPZIiSuKseadjHc9uLkRihPlZ0peXPzeySYCKng9s6CgSdf3JvA |
| 5 | read | linkedin.com | Optimizing Large-Scale Lookup Systems with Bloom Filters: A Probabilistic Data Structure to Accelerate Database Lookups and Minimize Disk I/O |  | https://www.linkedin.com/pulse/optimizing-large-scale-lookup-systems-bloom-filters-data-sami-olgcc |
| 6 | read | tsapps.nist.gov | A New Analysis of the False-Positive Rate of a Bloom Filter |  | https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=903775 |
| 7 | read | en.wikipedia.org | Bloom filter |  | https://en.wikipedia.org/wiki/Bloom_filter |
| 8 | blocked | cstheory.stackexchange.com | A probabilistic set with no false positives? | HTTP 403 | https://cstheory.stackexchange.com/questions/6596/a-probabilistic-set-with-no-false-positives |
| 9 | read | en.wikipedia.org | Bloom filters in bioinformatics |  | https://en.wikipedia.org/wiki/Bloom_filters_in_bioinformatics |
| 10 | read | dotat.at | Some notes on Bloom filters – Tony Finch |  | https://dotat.at/@/2008-01-27-some-notes-on-bloom-filters.html |
| 11 | read | cs.rpi.edu | Randomized Algorithms - Bloom filters: checking membership with tiny memory |  | https://cs.rpi.edu/~gittea/old-site/teaching/fall2026/randalg/files/lecture9-handout.pdf |

## Search results not picked

(none)

## Passages selected

Finding: error APIStatusError: Error code: 418 - round input dump: not sent to a model

### P1: A New Analysis of the False-Positive Rate of a Bloom Filter (125 words)

https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=903775  

````text
An object is tested for set membership by inputting it to the same group of k hash functions. If all k generated array 
positions are set to 1, then the object is probably a member. Non-member objects may coincidentally map to set bit 
positions in the Bloom filter array, thus false positives are possible. False negatives are not possible. The probability 
of a false positive – or false positive rate – of a Bloom filter is a function of the randomness of the values generated 
by the hash functions and of m, n, and k (n is the number of objects mapped into the Bloom filter). Given the 
widespread application of Bloom filters, a thorough and correct understanding of the false positive rate is needed.
````

### P2: Bloom Filter Explained: Where It Fits in System Design (154 words)

https://www.matthewswong.com/en/blog/bloom-filter-explained-system-design  

````text
This post explains the Bloom filter as a way to answer that no cheaply. It covers how the bit array and the k hash functions work, derives m and k from n and p with the arithmetic shown, and runs a TypeScript implementation against 1,000,000 keys to measure the real false-positive rate. The claims about Redis, Cassandra and Bigtable come from their own documentation, linked at the end. The web crawler and key-value store design posts on this site both lean on Bloom filters; this one is the deep dive they point at.
What is a Bloom filter, and what does it promise?
A Bloom filter is a space-efficient probabilistic data structure that tests whether an element is a member of a set. Burton Bloom described it in 1970. Its answer has exactly two forms: possibly in the set, or definitely not in the set. False positives are possible and false negatives are not.
````

### P3: Probabilistic Data Structures in Go: Building and Benchmarking a Bloom Filter (123 words)

https://dev.to/umangsinha12/probabilistic-data-structures-in-go-building-and-benchmarking-a-bloom-filter-5b4k  

````text
What is a Bloom Filter?
A Bloom filter is a probabilistic data structure used to test whether an element is a member of a set. It can return two possible answers:
- “Definitely not present”
- “Possibly present”
It’s fast, memory-efficient, and beautifully suited for large-scale systems where precision can be traded for performance.
Why “Probabilistic”?
Bloom filters are “probabilistic” because they allow false positives. That is, they might say an element is present even when it’s not. But the beauty is, they never give false negatives. If the filter says something isn't there, you can trust it.
This simple guarantee unlocks powerful optimizations in real-world systems.
A Bloom filter starts with:
- A bit array of size m, all initialized to 0
````

### P4: Optimizing Large-Scale Lookup Systems with Bloom Filters: A Probabilistic Data Structure to Accelerate Database Lookups and Minimize Disk I/O (138 words)

https://www.linkedin.com/pulse/optimizing-large-scale-lookup-systems-bloom-filters-data-sami-olgcc  

````text
3. Use Multiple Bloom Filters to Reduce False Positives
A powerful technique to reduce false positives is to use multiple independent Bloom filters.
Here’s how it works:
          
      
        
    Instead of relying on a single Bloom filter, you insert the same item into multiple Bloom filters, each with its own hash functions and bit array.
    When checking for membership, you query all the Bloom filters.
    Only if all filters return “maybe,” you consider the item as potentially present.
    If any one filter returns “definitely not,” you know the item is definitely not in the set.
      
This strategy reduces the chance of false positives significantly, since the likelihood of all filters falsely returning “maybe” simultaneously is much lower than just one.
It’s especially useful in high-accuracy applications where the standard false positive rate of a single Bloom filter is too high.
````

### P5: Probabilistic Data Structures in Go: Building and Benchmarking a Bloom Filter (136 words)

https://dev.to/umangsinha12/probabilistic-data-structures-in-go-building-and-benchmarking-a-bloom-filter-5b4k  

````text
So, bloom filters give you a guaranteed no or a maybe yes.
If we query "bloom" again, we’ll get the same indices 1, 4, and 6. All are set to 1, so the bloom filter returns true, meaning "bloom" might be present. And in this case, it’s correct.

Now, let’s insert another word - "filter". Suppose its hash functions return indices 4, 5, and 7. The updated bit array becomes:

Notice the collision at index 4? Both "bloom" and "filter" caused that bit to be set. There’s no way to tell whether it was set by "bloom" or "filter". This ambiguity is at the heart of how bloom filters trade precision for speed and space.
False positives:
Since Bloom filters rely on shared bit positions, it’s possible for unrelated items to appear present just by chance.
````

### P6: Bloom filter - Wikipedia (90 words)

https://en.wikipedia.org/wiki/Bloom_filter  

````text
In computing, a Bloom filter is a space-efficient probabilistic data structure, conceived by Burton Howard Bloom in 1970, that is used to test whether an element is a member of a set. False positive matches are possible, but false negatives are not – in other words, a query returns either "possibly in set" or "definitely not in set". Elements can be added to the set, but not removed (though this can be addressed with the counting Bloom filter variant); the more items added, the larger the probability of false positives.
````

### P7: Bloom filters in bioinformatics - Wikipedia (169 words)

https://en.wikipedia.org/wiki/Bloom_filters_in_bioinformatics  

````text
Bloom filters in bioinformatics
Bloom filters are space-efficient probabilistic data structures used to test whether an element is a part of a set. Bloom filters require much less space than other data structures for representing sets, however the downside of Bloom filters is that there is a false positive rate when querying the data structure. Since multiple elements may have the same hash values for a number of hash functions, then there is a probability that querying for a non-existent element may return a positive if another element with the same hash values has been added to the Bloom filter. Assuming that the hash function has equal probability of selecting any index of the Bloom filter, the false positive rate of querying a Bloom filter is a function of the number of bits, number of hash functions and number of elements of the Bloom filter. This allows the user to manage the risk of a getting a false positive by compromising on the space benefits of the Bloom filter.
````

### P8: Optimizing Large-Scale Lookup Systems with Bloom Filters: A Probabilistic Data Structure to Accelerate Database Lookups and Minimize Disk I/O (144 words)

https://www.linkedin.com/pulse/optimizing-large-scale-lookup-systems-bloom-filters-data-sami-olgcc  

````text
This combination gives spell checkers the speed and memory efficiency of a Bloom filter while keeping the accuracy of traditional dictionary lookups when needed.
Quick Note on Accuracy
Understanding Bloom filters requires accepting their probabilistic nature. They trade a small amount of accuracy for huge gains in speed and memory efficiency. Here's what that means in practice:
Why This Happens:
Bloom filters don't store the actual items—they store bit patterns derived from hashing each input. Because different inputs can set overlapping bits, it’s possible for multiple distinct items to appear identical from the filter’s perspective. That leads to false positives: the filter says an item might be present even if it was never added.
However, the reverse can't happen. If even one of the required bits is 0, you can be 100% certain the item was never inserted. That’s why false negatives are impossible.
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
[P1] (from A New Analysis of the False-Positive Rate of a Bloom Filter)
An object is tested for set membership by inputting it to the same group of k hash functions. If all k generated array 
positions are set to 1, then the object is probably a member. Non-member objects may coincidentally map to set bit 
positions in the Bloom filter array, thus false positives are possible. False negatives are not possible. The probability 
of a false positive – or false positive rate – of a Bloom filter is a function of the randomness of the values generated 
by the hash functions and of m, n, and k (n is the number of objects mapped into the Bloom filter). Given the 
widespread application of Bloom filters, a thorough and correct understanding of the false positive rate is needed.

[P2] (from Bloom Filter Explained: Where It Fits in System Design)
This post explains the Bloom filter as a way to answer that no cheaply. It covers how the bit array and the k hash functions work, derives m and k from n and p with the arithmetic shown, and runs a TypeScript implementation against 1,000,000 keys to measure the real false-positive rate. The claims about Redis, Cassandra and Bigtable come from their own documentation, linked at the end. The web crawler and key-value store design posts on this site both lean on Bloom filters; this one is the deep dive they point at.
What is a Bloom filter, and what does it promise?
A Bloom filter is a space-efficient probabilistic data structure that tests whether an element is a member of a set. Burton Bloom described it in 1970. Its answer has exactly two forms: possibly in the set, or definitely not in the set. False positives are possible and false negatives are not.

[P3] (from Probabilistic Data Structures in Go: Building and Benchmarking a Bloom Filter)
What is a Bloom Filter?
A Bloom filter is a probabilistic data structure used to test whether an element is a member of a set. It can return two possible answers:
- “Definitely not present”
- “Possibly present”
It’s fast, memory-efficient, and beautifully suited for large-scale systems where precision can be traded for performance.
Why “Probabilistic”?
Bloom filters are “probabilistic” because they allow false positives. That is, they might say an element is present even when it’s not. But the beauty is, they never give false negatives. If the filter says something isn't there, you can trust it.
This simple guarantee unlocks powerful optimizations in real-world systems.
A Bloom filter starts with:
- A bit array of size m, all initialized to 0

[P4] (from Optimizing Large-Scale Lookup Systems with Bloom Filters: A Probabilistic Data Structure to Accelerate Database Lookups and Minimize Disk I/O)
3. Use Multiple Bloom Filters to Reduce False Positives
A powerful technique to reduce false positives is to use multiple independent Bloom filters.
Here’s how it works:
          
      
        
    Instead of relying on a single Bloom filter, you insert the same item into multiple Bloom filters, each with its own hash functions and bit array.
    When checking for membership, you query all the Bloom filters.
    Only if all filters return “maybe,” you consider the item as potentially present.
    If any one filter returns “definitely not,” you know the item is definitely not in the set.
      
This strategy reduces the chance of false positives significantly, since the likelihood of all filters falsely returning “maybe” simultaneously is much lower than just one.
It’s especially useful in high-accuracy applications where the standard false positive rate of a single Bloom filter is too high.

[P5] (from Probabilistic Data Structures in Go: Building and Benchmarking a Bloom Filter)
So, bloom filters give you a guaranteed no or a maybe yes.
If we query "bloom" again, we’ll get the same indices 1, 4, and 6. All are set to 1, so the bloom filter returns true, meaning "bloom" might be present. And in this case, it’s correct.

Now, let’s insert another word - "filter". Suppose its hash functions return indices 4, 5, and 7. The updated bit array becomes:

Notice the collision at index 4? Both "bloom" and "filter" caused that bit to be set. There’s no way to tell whether it was set by "bloom" or "filter". This ambiguity is at the heart of how bloom filters trade precision for speed and space.
False positives:
Since Bloom filters rely on shared bit positions, it’s possible for unrelated items to appear present just by chance.

[P6] (from Bloom filter - Wikipedia)
In computing, a Bloom filter is a space-efficient probabilistic data structure, conceived by Burton Howard Bloom in 1970, that is used to test whether an element is a member of a set. False positive matches are possible, but false negatives are not – in other words, a query returns either "possibly in set" or "definitely not in set". Elements can be added to the set, but not removed (though this can be addressed with the counting Bloom filter variant); the more items added, the larger the probability of false positives.

[P7] (from Bloom filters in bioinformatics - Wikipedia)
Bloom filters in bioinformatics
Bloom filters are space-efficient probabilistic data structures used to test whether an element is a part of a set. Bloom filters require much less space than other data structures for representing sets, however the downside of Bloom filters is that there is a false positive rate when querying the data structure. Since multiple elements may have the same hash values for a number of hash functions, then there is a probability that querying for a non-existent element may return a positive if another element with the same hash values has been added to the Bloom filter. Assuming that the hash function has equal probability of selecting any index of the Bloom filter, the false positive rate of querying a Bloom filter is a function of the number of bits, number of hash functions and number of elements of the Bloom filter. This allows the user to manage the risk of a getting a false positive by compromising on the space benefits of the Bloom filter.

[P8] (from Optimizing Large-Scale Lookup Systems with Bloom Filters: A Probabilistic Data Structure to Accelerate Database Lookups and Minimize Disk I/O)
This combination gives spell checkers the speed and memory efficiency of a Bloom filter while keeping the accuracy of traditional dictionary lookups when needed.
Quick Note on Accuracy
Understanding Bloom filters requires accepting their probabilistic nature. They trade a small amount of accuracy for huge gains in speed and memory efficiency. Here's what that means in practice:
Why This Happens:
Bloom filters don't store the actual items—they store bit patterns derived from hashing each input. Because different inputs can set overlapping bits, it’s possible for multiple distinct items to appear identical from the filter’s perspective. That leads to false positives: the filter says an item might be present even if it was never added.
However, the reverse can't happen. If even one of the required bits is 0, you can be 100% certain the item was never inserted. That’s why false negatives are impossible.

````

## Errors and warnings

(none)

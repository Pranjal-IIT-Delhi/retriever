# fact-canberra

**Question:** What is the capital of Australia?

Category: fact · as_of: - · mode rounds, budget standard
The system assumes you cache the prompt and schema where you host the model. Tokens: 2230 of question material; fixed apart, not in that count: system prompt 552 + schema 1782 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)).
Model requests stopped before sending: 1. Seconds: 14.1.

## Queries

1. What is the capital of Australia?
2. capital Australia

## Search calls

| provider | query | outcome | results | seconds | error |
|---|---|---|---|---|---|
| wikipedia | What is the capital of Australia? | results | 6 | 0.922 |  |
| exa | capital Australia | results | 6 | 1.063 |  |
| wikipedia | capital Australia | results | 6 | 1.39 |  |
| tavily | What is the capital of Australia? | results | 6 | 1.641 |  |
| jina | capital Australia | results | 6 | 1.765 |  |
| exa | What is the capital of Australia? | results | 6 | 1.797 |  |
| tavily | capital Australia | results | 6 | 1.953 |  |
| jina | What is the capital of Australia? | results | 6 | 2.063 |  |

Retries after rate limits: 0.

## Pages picked

| rank | verdict | site | title | note | url |
|---|---|---|---|---|---|
| 1 | read | britannica.com | What is the capital of Australia? \| Britannica |  | https://www.britannica.com/question/What-is-the-capital-of-Australia |
| 2 | read | insideaustraliatravel.com | What Is the Capital City of Australia? |  | https://www.insideaustraliatravel.com/faqs/australia-capital-city |
| 3 | read | en.wikipedia.org | Australian Capital Territory |  | https://en.wikipedia.org/wiki/Australian_Capital_Territory |
| 4 | read | en.wikipedia.org | List of Australian capital cities |  | https://en.wikipedia.org/wiki/List_of_Australian_capital_cities |
| 5 | read | en.wikipedia.org | Canberra |  | https://en.wikipedia.org/wiki/Canberra |
| 6 | read | canberra.com.au | Where is Canberra \| Canberra |  | https://canberra.com.au/other/where-is-canberra |
| 7 | not needed | nca.gov.au | Canberra, the Seat of Government \| National Capital Authority |  | https://www.nca.gov.au/education/canberras-history/canberra-seat-government |
| 8 | failed | immi.homeaffairs.gov.au | Australian Citizenship - Our Common Bond \| TESTABLE | PDF too large | https://immi.homeaffairs.gov.au/citizenship-subsite/files/our-common-bond-testable.pdf |
| 9 | read | immi.homeaffairs.gov.au | Transcript - Episode 2 |  | https://immi.homeaffairs.gov.au/citizenship/test-and-interview/listen-to-podcast/transcript-episode-2 |

## Search results not picked

(none)

## Passages selected

Finding: error APIStatusError: Error code: 418 - round input dump: not sent to a model

### P1: What is the capital of Australia? \| Britannica (111 words)

https://www.britannica.com/question/What-is-the-capital-of-Australia  

````text
The capital of Australia is Canberra, located in the southeast between the larger cities of Sydney and Melbourne. Canberra occupies part of the Australian Capital Territory (ACT), in southeastern Australia, and lies astride the Molonglo River, which is a tributary of the Murrumbidgee River. The city lies on a plain at the foot of 6,200-foot (1,900-metre) spurs of the Australian Alps, enjoying warm summers and cool winters and receiving considerably less rainfall than the surrounding highlands.
			verifiedCite
		
			While every effort has been made to follow citation style rules, there may be some discrepancies.
			Please refer to the appropriate style manual or other sources if you have any questions.
		
Select Citation Style
````

### P2: Immigration and citizenship Website (122 words)

https://immi.homeaffairs.gov.au/citizenship/test-and-interview/listen-to-podcast/transcript-episode-2  
Context: Australia’s states and territories

````text
- Melbourne is the capital city of Victoria
- Brisbane is the capital city of Queensland
- Perth is the capital city of Western Australia
- Adelaide is the capital city of South Australia
- Hobart is the capital city of Tasmania
- Canberra is the capital city of the Australian Capital Territory, and
- Darwin is the capital city of the Northern Territory.
Traditions and symbols - Welcome to Country and Acknowledgement of Country Protocols
A Welcome to Country is a cultural practice performed by an Aboriginal or Torres Strait Islander custodian of the local region, welcoming visitors to their traditional land.
An Acknowledgement of Country may be delivered at meetings and events, and anyone can deliver an Acknowledgement of Country.
````

### P3: List of Australian capital cities - Wikipedia (420 words)

https://en.wikipedia.org/wiki/List_of_Australian_capital_cities  

````text
List of Australian capital cities
There are eight capital cities in Australia, each of which functions as the seat of government for its state or territory. One of these, Canberra, is also the national capital. Section 125 of the Constitution of Australia specified that the seat of the national government, that is, the national capital, would be in its own territory within New South Wales, at least 100 miles (161 km) from Sydney. The Constitution specified that until this national capital was ready, the Parliament would sit in Melbourne. In 1927, the national capital was finally ready and the national government relocated from its former seat in Melbourne to Canberra within the Australian Capital Territory (or the Federal Capital Territory as it was known at the time).
In each state and internal territory, the capital is also the jurisdiction's most populous city. The Australian external territory of Norfolk Island has its official capital at Kingston, although this acts merely as the administrative centre of government; its de facto capital is Burnt Pine.[1]
|   | 
| State and territory capitals of Australia |  |  |  |  |  |  |  | 
|---|---|---|---|---|---|---|---|
| State/territory | Capital | City population[2] | State/territory population[3] | Percentage of state/territory population in capital city | Established | Capital since | Image | 
|---|---|---|---|---|---|---|---|
|  New South Wales | Sydney | 5,029,768 | 7,759,274 | 64.82% | 1788 | 1788 |  | 
|  Victoria | Melbourne | 4,725,316 | 6,179,249 | 76.47% | 1835 | 1851 |  | 
|  Queensland | Brisbane | 2,360,241 | 4,848,877 | 48.68% | 1825 | 1860 |  | 
|  Western Australia | Perth | 2,022,044 | 2,558,951 | 79.02% | 1829 | 1829 |  | 
|  South Australia | Adelaide | 1,324,279 | 1,713,054 | 77.31% | 1836 | 1836 |  | 
|  Tasmania | Hobart | 224,462 | 517,588 | 43.37% | 1804 | 1826 |  | 
|  Australian Capital Territory | Canberra | 403,468 | 403,468 | 100.00% | 1913 | 1913 |  | 
|  Northern Territory | Darwin | 145,916 | 245,740 | 59.38% | 1869 | 1911 |  | 
References
[edit]
- ↑ Norfolk Island - Kingston https://www.pitcairners.org/vt_kingston.html Norfolk Island's Home on the Web
- ↑ Statistics, c=AU; o=Commonwealth of Australia; ou=Australian Bureau of (28 July 2017). "Main Features - Main Features". www.abs.gov.au.{{cite web}}:  CS1 maint: multiple names: authors list (link)
- ↑ Statistics, c=AU; o=Commonwealth of Australia; ou=Australian Bureau of (28 July 2017). "Details - Main Features". www.abs.gov.au.{{cite web}}:  CS1 maint: multiple names: authors list (link)
````

### P4: Australian Capital Territory - Wikipedia (113 words)

https://en.wikipedia.org/wiki/Australian_Capital_Territory  

````text
The Australian Capital Territory (ACT), known as the Federal Capital Territory until 1938, is an internal territory of Australia. Canberra, the capital city of Australia, is situated within the territory and is the territory's primate city. The Australian Capital Territory is located in southeastern Australia as an enclave surrounded by the state of New South Wales. The territory was excised from New South Wales in 1911 to serve as the seat of government for the Commonwealth, in accordance with Section 125 of the Australian Constitution. Today, the ACT hosts important institutions, such as the Parliament of Australia and High Court of Australia, as well as the headquarters of many federal departments and agencies.
````

### P5: Canberra - Wikipedia (98 words)

https://en.wikipedia.org/wiki/Canberra  

````text
Canberra (/ˈkænbrə/ ⓘ KAN-brə; Ngunawal: Kanbarra) is the capital city of Australia and the largest population centre in the Australian Capital Territory. With an estimated population of 484,630 as of 2025, Canberra is Australia's largest inland city and the eighth-largest Australian city by population. The city occupies most of the northern quadrant of the Australian Capital Territory, and its urban sprawl borders the state of New South Wales to the northwest, northeast and southeast. The Brindabellas are located south and west of the city, and form the northern part of the Australian Alps, the country's highest mountain range.
````

### P6: What Is the Capital City of Australia? (367 words)

https://www.insideaustraliatravel.com/faqs/australia-capital-city  

````text
The capital city of Australia is Canberra, not Sydney or Melbourne. Canberra is located in the Australian Capital Territory, inland from the east coast and surrounded by New South Wales. It became the seat of federal parliament in 1927, after being chosen as a planned capital between Sydney and Melbourne.
Why Canberra Is the Capital
Many travellers guess that Sydney is Australia’s capital because it is the largest city and one of the main international arrival points. Melbourne is another common guess, as it was the temporary seat of federal parliament before Canberra took over.
Canberra was chosen as a compromise between Sydney and Melbourne, which were both major cities at the time of Federation. The city was designed as a planned capital and became the home of federal parliament in 1927.
Today, Canberra sits within the Australian Capital Territory, often shortened to ACT. It is around three hours by road from Sydney, making it a practical stop on some east coast itineraries.
What Is There to See in Canberra?
Canberra is known for national institutions, museums, galleries, memorials and political landmarks. Key places include Parliament House, the Australian War Memorial, the National Gallery of Australia, the National Museum of Australia and Lake Burley Griffin.
For travellers who enjoy culture, history and city touring, Canberra can fit neatly between Melbourne and Sydney. The Capital City Classic includes Canberra as part of a Melbourne to Sydney journey, with time for Parliament House and other city highlights.
Canberra also appears on guided touring routes such as AAT Kings Southern Capitals Meets Bush Tour, which links three major south-eastern cities in one trip.
Should You Visit Canberra on an Australia Trip?
Canberra is worth considering if you are interested in Australian history, politics, museums or slower-paced city touring. It is not usually a beach or nightlife destination in the way Sydney or Melbourne can be, but it gives useful context to the country.
It can work well as part of a New South Wales journey, especially if you are travelling between Sydney and the southern coast or continuing towards Victoria. For travellers planning around culture and heritage, the Culture & Heritage Tours collection is a helpful place to compare options.
````

### P7: Canberra - Wikipedia (121 words)

https://en.wikipedia.org/wiki/Canberra  
Context: Citations

````text
- ↑ Fitzgerald 1987, p. 93.
- 1 2 3 Tom Lawrence, "The competition for the plan of Canberra", in supplement "Australia - 100 Years a Nation", The Canberra Times, 1 January 2001
- ↑ Fitzgerald 1987, p. 100.
- ↑ Gillespie 1991, p. 178.
- ↑ Wigmore 1971, pp. 160–166.
- ↑ Wigmore 1971, p. 63.
- ↑ Gillespie 1991, p. 303.
- ↑ "Naming the Federal Capital of Australia", Australian Screen, National Film & Sound Archive, 1913, archived from the original on 17 February 2014
- ↑ Fitzgerald 1987, p. 103.
- ↑ Australian Bureau of Statistics 1963.
- ↑ "View Naming the Federal Capital of Australia". YouTube. 12 March 1913. Archived from the original on 28 October 2021.
````

### P8: Australian Capital Territory - Wikipedia (111 words)

https://en.wikipedia.org/wiki/Australian_Capital_Territory  

````text
On 1 January 1901, the self-governing Australian colonies federated to form the Commonwealth of Australia. Section 125 of the Australian Constitution provided that a tract of land, situated in New South Wales and not less than 100 miles (160 km) from Sydney, would be ceded to the new federal government. Following discussion and exploration of various sites within New South Wales, the Seat of Government Act 1908 was passed in 1908, and specified a capital in the Yass-Canberra region. The territory was transferred to the federal government by New South Wales on 1 January 1911, and on 12 March 1913, the city of Canberra was officially proclaimed as the nation's capital.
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
What is the capital of Australia?

ANSWER SO FAR:
(none yet)

FACTS ALREADY VERIFIED:
(none yet)

PASSAGES:
[P1] (from What is the capital of Australia? | Britannica)
The capital of Australia is Canberra, located in the southeast between the larger cities of Sydney and Melbourne. Canberra occupies part of the Australian Capital Territory (ACT), in southeastern Australia, and lies astride the Molonglo River, which is a tributary of the Murrumbidgee River. The city lies on a plain at the foot of 6,200-foot (1,900-metre) spurs of the Australian Alps, enjoying warm summers and cool winters and receiving considerably less rainfall than the surrounding highlands.
			verifiedCite
		
			While every effort has been made to follow citation style rules, there may be some discrepancies.
			Please refer to the appropriate style manual or other sources if you have any questions.
		
Select Citation Style

[P2] (from Immigration and citizenship Website; Australia’s states and territories)
- Melbourne is the capital city of Victoria
- Brisbane is the capital city of Queensland
- Perth is the capital city of Western Australia
- Adelaide is the capital city of South Australia
- Hobart is the capital city of Tasmania
- Canberra is the capital city of the Australian Capital Territory, and
- Darwin is the capital city of the Northern Territory.
Traditions and symbols - Welcome to Country and Acknowledgement of Country Protocols
A Welcome to Country is a cultural practice performed by an Aboriginal or Torres Strait Islander custodian of the local region, welcoming visitors to their traditional land.
An Acknowledgement of Country may be delivered at meetings and events, and anyone can deliver an Acknowledgement of Country.

[P3] (from List of Australian capital cities - Wikipedia)
List of Australian capital cities
There are eight capital cities in Australia, each of which functions as the seat of government for its state or territory. One of these, Canberra, is also the national capital. Section 125 of the Constitution of Australia specified that the seat of the national government, that is, the national capital, would be in its own territory within New South Wales, at least 100 miles (161 km) from Sydney. The Constitution specified that until this national capital was ready, the Parliament would sit in Melbourne. In 1927, the national capital was finally ready and the national government relocated from its former seat in Melbourne to Canberra within the Australian Capital Territory (or the Federal Capital Territory as it was known at the time).
In each state and internal territory, the capital is also the jurisdiction's most populous city. The Australian external territory of Norfolk Island has its official capital at Kingston, although this acts merely as the administrative centre of government; its de facto capital is Burnt Pine.[1]
|   | 
| State and territory capitals of Australia |  |  |  |  |  |  |  | 
|---|---|---|---|---|---|---|---|
| State/territory | Capital | City population[2] | State/territory population[3] | Percentage of state/territory population in capital city | Established | Capital since | Image | 
|---|---|---|---|---|---|---|---|
|  New South Wales | Sydney | 5,029,768 | 7,759,274 | 64.82% | 1788 | 1788 |  | 
|  Victoria | Melbourne | 4,725,316 | 6,179,249 | 76.47% | 1835 | 1851 |  | 
|  Queensland | Brisbane | 2,360,241 | 4,848,877 | 48.68% | 1825 | 1860 |  | 
|  Western Australia | Perth | 2,022,044 | 2,558,951 | 79.02% | 1829 | 1829 |  | 
|  South Australia | Adelaide | 1,324,279 | 1,713,054 | 77.31% | 1836 | 1836 |  | 
|  Tasmania | Hobart | 224,462 | 517,588 | 43.37% | 1804 | 1826 |  | 
|  Australian Capital Territory | Canberra | 403,468 | 403,468 | 100.00% | 1913 | 1913 |  | 
|  Northern Territory | Darwin | 145,916 | 245,740 | 59.38% | 1869 | 1911 |  | 
References
[edit]
- ↑ Norfolk Island - Kingston https://www.pitcairners.org/vt_kingston.html Norfolk Island's Home on the Web
- ↑ Statistics, c=AU; o=Commonwealth of Australia; ou=Australian Bureau of (28 July 2017). "Main Features - Main Features". www.abs.gov.au.{{cite web}}:  CS1 maint: multiple names: authors list (link)
- ↑ Statistics, c=AU; o=Commonwealth of Australia; ou=Australian Bureau of (28 July 2017). "Details - Main Features". www.abs.gov.au.{{cite web}}:  CS1 maint: multiple names: authors list (link)

[P4] (from Australian Capital Territory - Wikipedia)
The Australian Capital Territory (ACT), known as the Federal Capital Territory until 1938, is an internal territory of Australia. Canberra, the capital city of Australia, is situated within the territory and is the territory's primate city. The Australian Capital Territory is located in southeastern Australia as an enclave surrounded by the state of New South Wales. The territory was excised from New South Wales in 1911 to serve as the seat of government for the Commonwealth, in accordance with Section 125 of the Australian Constitution. Today, the ACT hosts important institutions, such as the Parliament of Australia and High Court of Australia, as well as the headquarters of many federal departments and agencies.

[P5] (from Canberra - Wikipedia)
Canberra (/ˈkænbrə/ ⓘ KAN-brə; Ngunawal: Kanbarra) is the capital city of Australia and the largest population centre in the Australian Capital Territory. With an estimated population of 484,630 as of 2025, Canberra is Australia's largest inland city and the eighth-largest Australian city by population. The city occupies most of the northern quadrant of the Australian Capital Territory, and its urban sprawl borders the state of New South Wales to the northwest, northeast and southeast. The Brindabellas are located south and west of the city, and form the northern part of the Australian Alps, the country's highest mountain range.

[P6] (from What Is the Capital City of Australia?)
The capital city of Australia is Canberra, not Sydney or Melbourne. Canberra is located in the Australian Capital Territory, inland from the east coast and surrounded by New South Wales. It became the seat of federal parliament in 1927, after being chosen as a planned capital between Sydney and Melbourne.
Why Canberra Is the Capital
Many travellers guess that Sydney is Australia’s capital because it is the largest city and one of the main international arrival points. Melbourne is another common guess, as it was the temporary seat of federal parliament before Canberra took over.
Canberra was chosen as a compromise between Sydney and Melbourne, which were both major cities at the time of Federation. The city was designed as a planned capital and became the home of federal parliament in 1927.
Today, Canberra sits within the Australian Capital Territory, often shortened to ACT. It is around three hours by road from Sydney, making it a practical stop on some east coast itineraries.
What Is There to See in Canberra?
Canberra is known for national institutions, museums, galleries, memorials and political landmarks. Key places include Parliament House, the Australian War Memorial, the National Gallery of Australia, the National Museum of Australia and Lake Burley Griffin.
For travellers who enjoy culture, history and city touring, Canberra can fit neatly between Melbourne and Sydney. The Capital City Classic includes Canberra as part of a Melbourne to Sydney journey, with time for Parliament House and other city highlights.
Canberra also appears on guided touring routes such as AAT Kings Southern Capitals Meets Bush Tour, which links three major south-eastern cities in one trip.
Should You Visit Canberra on an Australia Trip?
Canberra is worth considering if you are interested in Australian history, politics, museums or slower-paced city touring. It is not usually a beach or nightlife destination in the way Sydney or Melbourne can be, but it gives useful context to the country.
It can work well as part of a New South Wales journey, especially if you are travelling between Sydney and the southern coast or continuing towards Victoria. For travellers planning around culture and heritage, the Culture & Heritage Tours collection is a helpful place to compare options.

[P7] (from Canberra - Wikipedia; Citations)
- ↑ Fitzgerald 1987, p. 93.
- 1 2 3 Tom Lawrence, "The competition for the plan of Canberra", in supplement "Australia - 100 Years a Nation", The Canberra Times, 1 January 2001
- ↑ Fitzgerald 1987, p. 100.
- ↑ Gillespie 1991, p. 178.
- ↑ Wigmore 1971, pp. 160–166.
- ↑ Wigmore 1971, p. 63.
- ↑ Gillespie 1991, p. 303.
- ↑ "Naming the Federal Capital of Australia", Australian Screen, National Film & Sound Archive, 1913, archived from the original on 17 February 2014
- ↑ Fitzgerald 1987, p. 103.
- ↑ Australian Bureau of Statistics 1963.
- ↑ "View Naming the Federal Capital of Australia". YouTube. 12 March 1913. Archived from the original on 28 October 2021.

[P8] (from Australian Capital Territory - Wikipedia)
On 1 January 1901, the self-governing Australian colonies federated to form the Commonwealth of Australia. Section 125 of the Australian Constitution provided that a tract of land, situated in New South Wales and not less than 100 miles (160 km) from Sydney, would be ceded to the new federal government. Following discussion and exploration of various sites within New South Wales, the Seat of Government Act 1908 was passed in 1908, and specified a capital in the Yass-Canberra region. The territory was transferred to the federal government by New South Wales on 1 January 1911, and on 12 March 1913, the city of Canberra was officially proclaimed as the nation's capital.

````

## Errors and warnings

(none)

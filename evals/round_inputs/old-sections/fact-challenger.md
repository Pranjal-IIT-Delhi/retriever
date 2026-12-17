# fact-challenger

**Question:** What is the deepest known point in Earth's oceans?

Category: fact · as_of: - · mode rounds, budget standard
The system assumes you cache the prompt and schema where you host the model. Tokens: 2255 of question material; fixed apart, not in that count: system prompt 552 + schema 1782 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)).
Model requests stopped before sending: 1. Seconds: 21.8.

## Queries

1. What is the deepest known point in Earth's oceans?
2. deepest known point Earth's oceans

## Search calls

| provider | query | outcome | results | seconds | error |
|---|---|---|---|---|---|
| tavily | What is the deepest known point in Earth's oceans? | HTTPStatusError |  | 1.0 | Client error '432 ' for url 'https://api.tavily.com/search' For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432 |
| tavily | deepest known point Earth's oceans | HTTPStatusError |  | 0.984 | Client error '432 ' for url 'https://api.tavily.com/search' For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432 |
| exa | What is the deepest known point in Earth's oceans? | results | 6 | 1.5 |  |
| exa | deepest known point Earth's oceans | results | 6 | 1.516 |  |
| jina | What is the deepest known point in Earth's oceans? | results | 6 | 2.375 |  |
| jina | deepest known point Earth's oceans | results | 6 | 3.125 |  |
| wikipedia | What is the deepest known point in Earth's oceans? | results | 6 | 9.359 |  |
| wikipedia | deepest known point Earth's oceans | results | 6 | 15.281 |  |

Retries after rate limits: 0.

## Pages picked

| rank | verdict | site | title | note | url |
|---|---|---|---|---|---|
| 1 | read | en.wikipedia.org | Challenger Deep |  | https://en.wikipedia.org/wiki/Challenger_Deep |
| 2 | read | oceanservice.noaa.gov | How deep is the ocean? |  | https://oceanservice.noaa.gov/facts/oceandepth.html |
| 3 | read | rmg.co.uk | Challenger Deep: the deepest point in the ocean \| Royal Museums Greenwich |  | https://www.rmg.co.uk/stories/ocean/challenger-deep-deepest-point-ocean |
| 4 | read | en.wikipedia.org | Mariana Trench |  | https://en.wikipedia.org/wiki/Mariana_Trench |
| 5 | read | ocean.si.edu | Mariana Trench |  | https://ocean.si.edu/planet-ocean/seafloor/mariana-trench |
| 6 | read | oceanexplorer.noaa.gov | How deep is the ocean? - NOAA Ocean Exploration |  | https://oceanexplorer.noaa.gov/ocean-fact/ocean-depth/ |
| 7 | not needed | en.wikipedia.org | Extremes on Earth |  | https://en.wikipedia.org/wiki/Extremes_on_Earth |
| 8 | not needed | en.wikipedia.org | Ocean |  | https://en.wikipedia.org/wiki/Ocean |

## Search results not picked

(none)

## Passages selected

Finding: error APIStatusError: Error code: 418 - round input dump: not sent to a model

### P1: Challenger Deep - Wikipedia (118 words)

https://en.wikipedia.org/wiki/Challenger_Deep  

````text
The Challenger Deep is the deepest known point of the seabed of Earth, located in the western Pacific Ocean at the southern end of the Mariana Trench, in the ocean territory of the Federated States of Micronesia.
The GEBCO Gazetteer of Undersea Feature Names indicates that the feature is situated at 11°22.4′N 142°35.5′E / 11.3733°N 142.5917°E and has an approximated maximum depth of 5,962 to 6,020 fathoms (10,903 to 11,009 m; 35,772 to 36,120 ft)[1] below sea level. A 2011 study placed the depth at 5,971 ± 5 fathoms (10,920 ± 9 m; 35,826 ± 30 ft)[2] with a 2021 study revising the value to 10,935 ± 6 m (35,876 ± 20 ft) at a 95% confidence level.[3]
````

### P2: Mariana Trench - Wikipedia (155 words)

https://en.wikipedia.org/wiki/Mariana_Trench  

````text
The Mariana Trench is the deepest oceanic trench on Earth, located in the western Pacific Ocean, about 200 kilometers (124 mi) east of the Mariana Islands. It is crescent-shaped and measures about 2,550 km (1,580 mi) in length and 69 km (43 mi) in width. The maximum known depth is 10,935 ± 6 meters (35,876 ± 20 ft; 5,979.3 ± 3.3 fathoms; 6.7947 ± 0.0037 mi) at the southern end of a small slot-shaped valley in its floor known as the Challenger Deep.[1] This makes the deepest point of the trench more than 2 km (1.2 mi) farther from sea level than the peak of Mount Everest.[a]
At the bottom of the trench the water column above exerts a pressure of 111 MPa (16,100 psi), approximately 1,100 times the standard atmospheric pressure at sea level or eight tons per square inch.[3][4] The temperature at the bottom is 1 to 4 °C (34 to 39 °F).[5]
````

### P3: Challenger Deep - Wikipedia (130 words)

https://en.wikipedia.org/wiki/Challenger_Deep  

````text
In 2018-2019, the deepest points of each ocean were mapped using a full-ocean depth Kongsberg EM 124 multibeam echosounder aboard DSSV Pressure Drop. In 2021, a data paper was published by Cassandra Bongiovanni, Heather A. Stewart and Alan J. Jamieson regarding the gathered data donated to GEBCO. The deepest depth recorded in the 2019 Challenger Deep sonar mapping was 10,924 m (35,840 ft) ±15 m (49 ft) at 11°22′08″N 142°35′13″E / 11.369°N 142.587°E in the eastern basin. This depth closely agrees with the deepest point (10,925 m (35,843 ft) ±12 m (39 ft)) determined by the Van Haren et al. sonar bathymetry. The geodetic position of the deepest depth according to the Van Haren et al. significantly differs (about 42 km (26 mi) to the west) with the 2021 paper.
````

### P4: Challenger Deep: the deepest point in the ocean (148 words)

https://www.rmg.co.uk/stories/ocean/challenger-deep-deepest-point-ocean  

````text
Challenger Deep is the deepest point in the deepest part of the ocean.
If you dropped Mount Everest into it, the peak wouldn’t just disappear beneath the waves: it would lie more than a mile underwater.
Challenger Deep is a place of complete darkness and bone-crushing pressure. But humans have still left their mark there...
Let's dive in:
The average depth of the ocean is around 3.7 kilometres (or 2.3 miles). Challenger Deep is nearly three times deeper.
- Depth: around 10,935 metres (35,876 feet)
- Pressure: over 1,000 times the standard pressure at sea level
- Temperature: water in Challenger Deep is only just above freezing, between 1°C and 4°C.
Where is Challenger Deep?
Challenger Deep is found within the Mariana Trench, a canyon in the western Pacific Ocean. The area is actually made up of three separate depressions or 'pools': the Western, Central and Eastern Pools.
````

### P5: Challenger Deep - Wikipedia (222 words)

https://en.wikipedia.org/wiki/Challenger_Deep  

````text
In 1875, during her transit from the Admiralty Islands in the Bismarck Archipelago to Yokohama in Japan, the three-masted sailing corvette HMS Challenger attempted to make landfall at Spanish Marianas (now Guam), but was set to the west by "baffling winds" preventing her crew from "visiting either the Carolines or the Ladrones."[29] Their altered path took them over the undersea canyon which later became known as the Challenger Deep. Depth soundings were taken by Baillie-weighted marked rope, and geographical locations were determined by celestial navigation (to an estimated accuracy of two nautical miles (3.7 km; 2.3 mi)). One of their samples was taken within fifteen miles of the deepest spot in all of Earth's oceans. On 23 March 1875, at sample station number #225, HMS Challenger recorded the bottom at 4,475 fathoms (26,850 ft; 8,184 m) deep, (the deepest sounding of her three-plus-year eastward circumnavigation of the Earth) at 11°24′N 143°16′E / 11.400°N 143.267°E – and confirmed it with a second sounding at the same location.[28] The Challenger expedition was the first major scientific expedition devoted entirely to the emerging science of oceanography, and the unlikely but serendipitous discovery of Earth's deepest depression was incredibly good fortune. For comparison, Earth's third deepest site (the Sirena Deep only 150 nautical miles east of the Challenger Deep), would remain undiscovered for another 122 years.
````

### P6: How deep is the ocean? - NOAA Ocean Exploration (299 words)

https://oceanexplorer.noaa.gov/ocean-fact/ocean-depth/  

````text
How deep is the ocean?
The average depth of the ocean is 3,682 meters, or 12,080 feet.
 
Remotely operated vehicle Deep Discoverer surveys an interesting geological feature during the final dive of the Windows to the Deep 2018 expedition. Image courtesy of NOAA Office of Ocean Exploration and Research. Download image (jpg, 36 KB).
Overall, the ocean is pretty deep; however, its bottom is not flat or uniform, which means water depths in the ocean also vary. The deepest place in the ocean measures 10,935 meters (35,876 feet) and is found in the Pacific Ocean’s Mariana Trench, at a place called Challenger Deep.
Because the ocean is a big place and difficult to study, if you search online to find the depth of the ocean, you may end up with a range of results.
The most-recent estimate of the average ocean depth of 3,682 meters (12,080 feet) was calculated in 2010 by scientists from NOAA and Woods Hole Oceanographic Institution using satellite measurements. These measurements revealed that the seafloor is much bumpier and mountainous than previously known and resulted in an average ocean depth that is less than previously calculated.
While satellite measurements have yielded better estimates of ocean depth than we have had in the past, rather than measuring the seafloor itself, satellites actually look at the sea surface and detect changes over features like a mountain on the seafloor. So the picture of the seafloor scientists get is far from perfect and is not a very good resolution.
High-resolution seafloor mapping, such as that conducted on NOAA Ship Okeanos Explorer, is needed to fine tune the satellite data. We have only mapped about 26 percent of the Earth’s seafloor in high resolution as of June 2024, meaning that estimates of average ocean depth remain just that: Estimates.
````

### P7: Mariana Trench - Wikipedia (128 words)

https://en.wikipedia.org/wiki/Mariana_Trench  

````text
References
- 1 2 3 Greenaway, Samuel F.; Sullivan, Kathryn D.; Umfress, S. Harper; Beittel, Alice B.; Wagner, Karl D. (December 2021). "Revised depth of the Challenger Deep from submersible transects; including a general method for precise, pressure-derived depths in the ocean". Deep Sea Research Part I: Oceanographic Research Papers. 178 103644. Bibcode:2021DSRI..17803644G. doi:10.1016/j.dsr.2021.103644.
- ↑ "Official height for Everest set". BBC News. 8 April 2010. Retrieved 24 June 2018.
- ↑ Yancey, P.H. (19 September 2023). "Trimethylamine N-oxide (TMAO): a unique counteracting osmolyte?". Paracelsus Proceedings of Experimental Medicine. 2(S1). CPBpress: 67–91. doi:10.33594/000000661.: 80
- ↑ Wei-Haas, Maya (8 February 2022). "Accidental implosion yields new measurement for ocean's deepest point". National Geographic. Retrieved 14 November 2026.
- ↑ "The Temperature in the Mariana Trench". Infoplease. 28 February 2017.
````

### P8: How deep is the ocean? (188 words)

https://oceanservice.noaa.gov/facts/oceandepth.html  

````text
An official website of the United States government. Here's how you know we're official.
A .gov website belongs to an official government organization in the United States.
A small lock or https:// means you’ve safely connected to a .gov website. Share sensitive information only on official, secure websites.
Active "smoker" hydrothermal vent chimneys about 9 meters tall are found deep in the Mariana Arc region in the Western Pacific Ocean. Credit: Pacific Ring of Fire 2004 Expedition. NOAA Office of Ocean Exploration; Dr. Bob Embley, NOAA PMEL, Chief Scientist.
The average depth of the ocean is about 3,682 meters (12,080 feet). The deepest part of the ocean is called the Challenger Deep and is located beneath the western Pacific Ocean in the southern end of the Mariana Trench, which runs several hundred kilometers southwest of the U.S. territorial island of Guam. Challenger Deep is approximately 10,935 meters (35,876 feet) deep. It is named after the HMS Challenger, whose crew first sounded the depths of the trench in 1875.
Volumes of the Earth's Oceans (NOAA National Centers for Environmental Information)
Author: NOAA
How to cite this article
Contact Us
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
What is the deepest known point in Earth's oceans?

ANSWER SO FAR:
(none yet)

FACTS ALREADY VERIFIED:
(none yet)

PASSAGES:
[P1] (from Challenger Deep - Wikipedia)
The Challenger Deep is the deepest known point of the seabed of Earth, located in the western Pacific Ocean at the southern end of the Mariana Trench, in the ocean territory of the Federated States of Micronesia.
The GEBCO Gazetteer of Undersea Feature Names indicates that the feature is situated at 11°22.4′N 142°35.5′E / 11.3733°N 142.5917°E and has an approximated maximum depth of 5,962 to 6,020 fathoms (10,903 to 11,009 m; 35,772 to 36,120 ft)[1] below sea level. A 2011 study placed the depth at 5,971 ± 5 fathoms (10,920 ± 9 m; 35,826 ± 30 ft)[2] with a 2021 study revising the value to 10,935 ± 6 m (35,876 ± 20 ft) at a 95% confidence level.[3]

[P2] (from Mariana Trench - Wikipedia)
The Mariana Trench is the deepest oceanic trench on Earth, located in the western Pacific Ocean, about 200 kilometers (124 mi) east of the Mariana Islands. It is crescent-shaped and measures about 2,550 km (1,580 mi) in length and 69 km (43 mi) in width. The maximum known depth is 10,935 ± 6 meters (35,876 ± 20 ft; 5,979.3 ± 3.3 fathoms; 6.7947 ± 0.0037 mi) at the southern end of a small slot-shaped valley in its floor known as the Challenger Deep.[1] This makes the deepest point of the trench more than 2 km (1.2 mi) farther from sea level than the peak of Mount Everest.[a]
At the bottom of the trench the water column above exerts a pressure of 111 MPa (16,100 psi), approximately 1,100 times the standard atmospheric pressure at sea level or eight tons per square inch.[3][4] The temperature at the bottom is 1 to 4 °C (34 to 39 °F).[5]

[P3] (from Challenger Deep - Wikipedia)
In 2018-2019, the deepest points of each ocean were mapped using a full-ocean depth Kongsberg EM 124 multibeam echosounder aboard DSSV Pressure Drop. In 2021, a data paper was published by Cassandra Bongiovanni, Heather A. Stewart and Alan J. Jamieson regarding the gathered data donated to GEBCO. The deepest depth recorded in the 2019 Challenger Deep sonar mapping was 10,924 m (35,840 ft) ±15 m (49 ft) at 11°22′08″N 142°35′13″E / 11.369°N 142.587°E in the eastern basin. This depth closely agrees with the deepest point (10,925 m (35,843 ft) ±12 m (39 ft)) determined by the Van Haren et al. sonar bathymetry. The geodetic position of the deepest depth according to the Van Haren et al. significantly differs (about 42 km (26 mi) to the west) with the 2021 paper.

[P4] (from Challenger Deep: the deepest point in the ocean)
Challenger Deep is the deepest point in the deepest part of the ocean.
If you dropped Mount Everest into it, the peak wouldn’t just disappear beneath the waves: it would lie more than a mile underwater.
Challenger Deep is a place of complete darkness and bone-crushing pressure. But humans have still left their mark there...
Let's dive in:
The average depth of the ocean is around 3.7 kilometres (or 2.3 miles). Challenger Deep is nearly three times deeper.
- Depth: around 10,935 metres (35,876 feet)
- Pressure: over 1,000 times the standard pressure at sea level
- Temperature: water in Challenger Deep is only just above freezing, between 1°C and 4°C.
Where is Challenger Deep?
Challenger Deep is found within the Mariana Trench, a canyon in the western Pacific Ocean. The area is actually made up of three separate depressions or 'pools': the Western, Central and Eastern Pools.

[P5] (from Challenger Deep - Wikipedia)
In 1875, during her transit from the Admiralty Islands in the Bismarck Archipelago to Yokohama in Japan, the three-masted sailing corvette HMS Challenger attempted to make landfall at Spanish Marianas (now Guam), but was set to the west by "baffling winds" preventing her crew from "visiting either the Carolines or the Ladrones."[29] Their altered path took them over the undersea canyon which later became known as the Challenger Deep. Depth soundings were taken by Baillie-weighted marked rope, and geographical locations were determined by celestial navigation (to an estimated accuracy of two nautical miles (3.7 km; 2.3 mi)). One of their samples was taken within fifteen miles of the deepest spot in all of Earth's oceans. On 23 March 1875, at sample station number #225, HMS Challenger recorded the bottom at 4,475 fathoms (26,850 ft; 8,184 m) deep, (the deepest sounding of her three-plus-year eastward circumnavigation of the Earth) at 11°24′N 143°16′E / 11.400°N 143.267°E – and confirmed it with a second sounding at the same location.[28] The Challenger expedition was the first major scientific expedition devoted entirely to the emerging science of oceanography, and the unlikely but serendipitous discovery of Earth's deepest depression was incredibly good fortune. For comparison, Earth's third deepest site (the Sirena Deep only 150 nautical miles east of the Challenger Deep), would remain undiscovered for another 122 years.

[P6] (from How deep is the ocean? - NOAA Ocean Exploration)
How deep is the ocean?
The average depth of the ocean is 3,682 meters, or 12,080 feet.
 
Remotely operated vehicle Deep Discoverer surveys an interesting geological feature during the final dive of the Windows to the Deep 2018 expedition. Image courtesy of NOAA Office of Ocean Exploration and Research. Download image (jpg, 36 KB).
Overall, the ocean is pretty deep; however, its bottom is not flat or uniform, which means water depths in the ocean also vary. The deepest place in the ocean measures 10,935 meters (35,876 feet) and is found in the Pacific Ocean’s Mariana Trench, at a place called Challenger Deep.
Because the ocean is a big place and difficult to study, if you search online to find the depth of the ocean, you may end up with a range of results.
The most-recent estimate of the average ocean depth of 3,682 meters (12,080 feet) was calculated in 2010 by scientists from NOAA and Woods Hole Oceanographic Institution using satellite measurements. These measurements revealed that the seafloor is much bumpier and mountainous than previously known and resulted in an average ocean depth that is less than previously calculated.
While satellite measurements have yielded better estimates of ocean depth than we have had in the past, rather than measuring the seafloor itself, satellites actually look at the sea surface and detect changes over features like a mountain on the seafloor. So the picture of the seafloor scientists get is far from perfect and is not a very good resolution.
High-resolution seafloor mapping, such as that conducted on NOAA Ship Okeanos Explorer, is needed to fine tune the satellite data. We have only mapped about 26 percent of the Earth’s seafloor in high resolution as of June 2024, meaning that estimates of average ocean depth remain just that: Estimates.

[P7] (from Mariana Trench - Wikipedia)
References
- 1 2 3 Greenaway, Samuel F.; Sullivan, Kathryn D.; Umfress, S. Harper; Beittel, Alice B.; Wagner, Karl D. (December 2021). "Revised depth of the Challenger Deep from submersible transects; including a general method for precise, pressure-derived depths in the ocean". Deep Sea Research Part I: Oceanographic Research Papers. 178 103644. Bibcode:2021DSRI..17803644G. doi:10.1016/j.dsr.2021.103644.
- ↑ "Official height for Everest set". BBC News. 8 April 2010. Retrieved 24 June 2018.
- ↑ Yancey, P.H. (19 September 2023). "Trimethylamine N-oxide (TMAO): a unique counteracting osmolyte?". Paracelsus Proceedings of Experimental Medicine. 2(S1). CPBpress: 67–91. doi:10.33594/000000661.: 80
- ↑ Wei-Haas, Maya (8 February 2022). "Accidental implosion yields new measurement for ocean's deepest point". National Geographic. Retrieved 14 November 2026.
- ↑ "The Temperature in the Mariana Trench". Infoplease. 28 February 2017.

[P8] (from How deep is the ocean?)
An official website of the United States government. Here's how you know we're official.
A .gov website belongs to an official government organization in the United States.
A small lock or https:// means you’ve safely connected to a .gov website. Share sensitive information only on official, secure websites.
Active "smoker" hydrothermal vent chimneys about 9 meters tall are found deep in the Mariana Arc region in the Western Pacific Ocean. Credit: Pacific Ring of Fire 2004 Expedition. NOAA Office of Ocean Exploration; Dr. Bob Embley, NOAA PMEL, Chief Scientist.
The average depth of the ocean is about 3,682 meters (12,080 feet). The deepest part of the ocean is called the Challenger Deep and is located beneath the western Pacific Ocean in the southern end of the Mariana Trench, which runs several hundred kilometers southwest of the U.S. territorial island of Guam. Challenger Deep is approximately 10,935 meters (35,876 feet) deep. It is named after the HMS Challenger, whose crew first sounded the depths of the trench in 1875.
Volumes of the Earth's Oceans (NOAA National Centers for Environmental Information)
Author: NOAA
How to cite this article
Contact Us

````

## Errors and warnings

- search tavily (What is the deepest known point in Earth's oceans?): HTTPStatusError Client error '432 ' for url 'https://api.tavily.com/search'
For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432
- search tavily (deepest known point Earth's oceans): HTTPStatusError Client error '432 ' for url 'https://api.tavily.com/search'
For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432

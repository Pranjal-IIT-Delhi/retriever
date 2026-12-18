# fact-boiling

**Question:** What is the boiling point of water at sea level in degrees Fahrenheit?

Category: fact · as_of: - · mode rounds, budget standard
The system assumes you cache the prompt and schema where you host the model. Tokens: 1620 of question material; fixed apart, not in that count: system prompt 552 + schema 1782 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)).
Model requests stopped before sending: 1. Seconds: 26.7.

## Queries

1. What is the boiling point of water at sea level in degrees Fahrenheit?
2. boiling point water sea level degrees Fahrenheit

## Search calls

| provider | query | outcome | results | seconds | error |
|---|---|---|---|---|---|
| tavily | boiling point water sea level degrees Fahrenheit | HTTPStatusError |  | 0.437 | Client error '432 ' for url 'https://api.tavily.com/search' For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432 |
| tavily | What is the boiling point of water at sea level in degrees Fahrenheit? | HTTPStatusError |  | 0.468 | Client error '432 ' for url 'https://api.tavily.com/search' For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432 |
| exa | What is the boiling point of water at sea level in degrees Fahrenheit? | results | 6 | 0.859 |  |
| exa | boiling point water sea level degrees Fahrenheit | results | 6 | 1.281 |  |
| jina | boiling point water sea level degrees Fahrenheit | results | 6 | 1.406 |  |
| jina | What is the boiling point of water at sea level in degrees Fahrenheit? | results | 6 | 1.578 |  |
| wikipedia | What is the boiling point of water at sea level in degrees Fahrenheit? | results | 6 | 10.906 |  |
| wikipedia | boiling point water sea level degrees Fahrenheit | results | 6 | 17.0 |  |

Retries after rate limits: 0.

## Pages picked

| rank | verdict | site | title | note | url |
|---|---|---|---|---|---|
| 1 | read | en.wikipedia.org | Boiling point |  | https://en.wikipedia.org/wiki/Boiling_point |
| 2 | read | en.wikipedia.org | Fahrenheit |  | https://en.wikipedia.org/wiki/Fahrenheit |
| 3 | read | salinity.oceansciences.org | Properties of Fresh & Sea Water - NASA Salinity: Learn More (Detail) |  | https://salinity.oceansciences.org/learn-more.htm?id=13 |
| 4 | read | fsis.usda.gov | High Altitude Cooking \| Food Safety and Inspection Service - USDA |  (via Jina Reader) | https://www.fsis.usda.gov/food-safety/safe-food-handling-and-preparation/food-safety-basics/high-altitude-cooking |
| 5 | read | en.wikipedia.org | Celsius |  | https://en.wikipedia.org/wiki/Celsius |
| 6 | read | nist.gov | SI Units – Temperature \| NIST |  | https://www.nist.gov/pml/owm/si-units-temperature |
| 7 | read | nchfp.uga.edu | Temperatures at which Water Boils at Different Elevations - National Center for Home Food Preservation |  | https://nchfp.uga.edu/how/can/general-information/temperatures-at-which-water-boils-at-different-elevations |
| 8 | read | pubs.usgs.gov | gip219.pdf - Water Science School [Bookmark] |  | https://pubs.usgs.gov/gip/219/gip219.pdf |

## Search results not picked

(none)

## Passages selected

Finding: error APIStatusError: Error code: 418 - round input dump: not sent to a model

### P1: Fahrenheit - Wikipedia (170 words)

https://en.wikipedia.org/wiki/Fahrenheit  

````text
The Fahrenheit scale (/ˈfærənhaɪt, ˈfɑːr-/) is a temperature scale based on one proposed in 1724 by Daniel Gabriel Fahrenheit (1686–1736).[1] It uses the degree Fahrenheit (symbol: °F) as the unit. Several accounts of how he originally defined his scale exist, but the original paper suggests the lower defining point, 0 °F, was established as the freezing temperature of a solution of brine made from a mixture of water, ice, and ammonium chloride (a salt).[2][3] The other limit established was his best estimate of the average human body temperature, originally set at 90 °F, then 96 °F (about 2.6 °F less than the modern value because the scale was later redefined).[2]
For much of the 20th century, the Fahrenheit scale was defined by two fixed points with a 180 °F separation: the temperature at which pure water freezes was defined as 32 °F and the boiling point of water was defined to be 212 °F, both at sea level and under standard atmospheric pressure. It is now formally defined using kelvins.[4][5]
````

### P2: Boiling point - Wikipedia (115 words)

https://en.wikipedia.org/wiki/Boiling_point  

````text
Boiling point

The boiling point of a substance is the temperature at which the vapor pressure of a liquid equals the pressure surrounding the liquid[1][2] and the liquid changes into a vapor.
The boiling point of a liquid varies depending upon the surrounding environmental pressure. A liquid in a partial vacuum, i.e., under a lower pressure, has a lower boiling point than when that liquid is at atmospheric pressure. Because of this, water boils at 100 °C, rounded from scientific precision of 99.97 °C (211.95 °F), under standard pressure at sea level, but at 93.4 °C (200.1 °F) at 1,905 metres (6,250 ft)[3] altitude. For a given pressure, different liquids will boil at different temperatures.
````

### P3: Boiling point - Wikipedia (78 words)

https://en.wikipedia.org/wiki/Boiling_point  

````text
Boiling point of water with elevation
[edit]
Following is a table of the change in the boiling point of water with elevation, at intervals of 500 meters over the range of human habitation [the Dead Sea at −430.5 metres (−1,412 ft) to La Rinconada, Peru at 5,100 m (16,700 ft)], then of 1,000 meters over the additional range of uninhabited surface elevation [up to Mount Everest at 8,849 metres (29,032 ft)], along with a similar range in Imperial.
````

### P4: Celsius - Wikipedia (145 words)

https://en.wikipedia.org/wiki/Celsius  

````text
History
[edit]

In 1742, Swedish astronomer Anders Celsius (1701–1744) created a temperature scale that was the reverse of the scale now known as "Celsius": 0 represented the boiling point of water, while 100 represented the freezing point of water.[5] In his paper Observations of two persistent degrees on a thermometer, he recounted his experiments showing that the melting point of ice is essentially unaffected by pressure. He also determined with remarkable precision how the boiling point of water varied as a function of atmospheric pressure. He proposed that the zero point of his temperature scale, being the boiling point, would be calibrated at the mean barometric pressure at mean sea level. This pressure is known as one standard atmosphere. The BIPM's 10th General Conference on Weights and Measures (CGPM) in 1954 defined one standard atmosphere to equal precisely 1,013,250 dynes per square centimeter (101.325 kPa).[6]
````

### P5: Fahrenheit - Wikipedia (123 words)

https://en.wikipedia.org/wiki/Fahrenheit  

````text
Fahrenheit soon after observed that water boils at about 212 degrees using this scale.[21] The use of the freezing and boiling points of water as thermometer fixed reference points became popular following the work of Anders Celsius, and these fixed points were adopted by a committee of the Royal Society led by Henry Cavendish in 1776–77.[22][23] Under this system, the Fahrenheit scale is redefined slightly so that the freezing point of water was exactly 32 °F, and the boiling point was exactly 212 °F, or 180 degrees higher. It is for this reason that normal human body temperature is approximately 98.6 °F (oral temperature) on the revised scale (whereas it was 90° on Fahrenheit's multiplication of Rømer, and 96° on his original scale).[24]
````

### P6: Fahrenheit - Wikipedia (144 words)

https://en.wikipedia.org/wiki/Fahrenheit  

````text
Historically, on the Fahrenheit scale the freezing point of water was 32 °F, and the boiling point was 212 °F (at standard atmospheric pressure). This put the boiling and freezing points of water 180 degrees apart.[11] Therefore, a degree on the Fahrenheit scale was 1⁄180 of the interval between the freezing point and the boiling point. On the Celsius scale, the freezing and boiling points of water were originally defined to be 100 degrees apart. A temperature interval of 1 °F was equal to an interval of 5⁄9 degrees Celsius. With the Fahrenheit and Celsius scales now both defined by the kelvin, this relationship was preserved, a temperature interval of 1 °F being equal to an interval of 5⁄9 K and of 5⁄9 °C. The Fahrenheit and Celsius scales intersect numerically at −40 in the respective unit (i.e., −40 °F corresponds to −40 °C).
````

### P7: Boiling point - Wikipedia (135 words)

https://en.wikipedia.org/wiki/Boiling_point  

````text
There are two conventions regarding the standard boiling point of water: The normal boiling point is commonly given as 100 °C (212 °F) (actually 99.97 °C (211.9 °F) following the thermodynamic definition of the Celsius scale based on the kelvin) at a pressure of 1 atm (101.325 kPa). The IUPAC-recommended standard boiling point of water at a standard pressure of 100 kPa (1 bar)[7] is 99.61 °C (211.3 °F).[6][8] For comparison, on top of Mount Everest, at 8,848 m (29,029 ft) elevation, the pressure is about 34 kPa (255 Torr)[9] and the boiling point of water is 71 °C (160 °F).[10] The Celsius temperature scale was defined until 1954 by two points: 0 °C being defined by the water freezing point and 100 °C being defined by the water boiling point at standard atmospheric pressure.
````

### P8: NASA Salinity: Learn More (Detail) (134 words)

https://salinity.oceansciences.org/learn-more.htm?id=13  

````text
Properties of Fresh & Sea Water
 Source: NASA Aquarius
[12-Feb-2010] Liquid water (H2O) is often perceived to be pretty ordinary as it is transparent, odorless, tasteless and ubiquitous. Water is unique in that it is the only natural substance that is found in all three states - liquid, solid (ice), and gas (steam) - at the temperatures normally found on Earth. Earth's water is constantly interacting, changing, and in movement. Water freezes at 32° Fahrenheit (F) and boils at 212°F (at sea level). In fact, water's freezing and boiling points are the baseline with which temperature is measured: 0° on the Celsius scale is water's freezing point, and 100° is water's boiling point. Water is unusual in that the solid form, ice, is less dense than the liquid form, which is why ice floats.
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
What is the boiling point of water at sea level in degrees Fahrenheit?

ANSWER SO FAR:
(none yet)

FACTS ALREADY VERIFIED:
(none yet)

PASSAGES:
[P1] (from Fahrenheit - Wikipedia)
The Fahrenheit scale (/ˈfærənhaɪt, ˈfɑːr-/) is a temperature scale based on one proposed in 1724 by Daniel Gabriel Fahrenheit (1686–1736).[1] It uses the degree Fahrenheit (symbol: °F) as the unit. Several accounts of how he originally defined his scale exist, but the original paper suggests the lower defining point, 0 °F, was established as the freezing temperature of a solution of brine made from a mixture of water, ice, and ammonium chloride (a salt).[2][3] The other limit established was his best estimate of the average human body temperature, originally set at 90 °F, then 96 °F (about 2.6 °F less than the modern value because the scale was later redefined).[2]
For much of the 20th century, the Fahrenheit scale was defined by two fixed points with a 180 °F separation: the temperature at which pure water freezes was defined as 32 °F and the boiling point of water was defined to be 212 °F, both at sea level and under standard atmospheric pressure. It is now formally defined using kelvins.[4][5]

[P2] (from Boiling point - Wikipedia)
Boiling point

The boiling point of a substance is the temperature at which the vapor pressure of a liquid equals the pressure surrounding the liquid[1][2] and the liquid changes into a vapor.
The boiling point of a liquid varies depending upon the surrounding environmental pressure. A liquid in a partial vacuum, i.e., under a lower pressure, has a lower boiling point than when that liquid is at atmospheric pressure. Because of this, water boils at 100 °C, rounded from scientific precision of 99.97 °C (211.95 °F), under standard pressure at sea level, but at 93.4 °C (200.1 °F) at 1,905 metres (6,250 ft)[3] altitude. For a given pressure, different liquids will boil at different temperatures.

[P3] (from Boiling point - Wikipedia)
Boiling point of water with elevation
[edit]
Following is a table of the change in the boiling point of water with elevation, at intervals of 500 meters over the range of human habitation [the Dead Sea at −430.5 metres (−1,412 ft) to La Rinconada, Peru at 5,100 m (16,700 ft)], then of 1,000 meters over the additional range of uninhabited surface elevation [up to Mount Everest at 8,849 metres (29,032 ft)], along with a similar range in Imperial.

[P4] (from Celsius - Wikipedia)
History
[edit]

In 1742, Swedish astronomer Anders Celsius (1701–1744) created a temperature scale that was the reverse of the scale now known as "Celsius": 0 represented the boiling point of water, while 100 represented the freezing point of water.[5] In his paper Observations of two persistent degrees on a thermometer, he recounted his experiments showing that the melting point of ice is essentially unaffected by pressure. He also determined with remarkable precision how the boiling point of water varied as a function of atmospheric pressure. He proposed that the zero point of his temperature scale, being the boiling point, would be calibrated at the mean barometric pressure at mean sea level. This pressure is known as one standard atmosphere. The BIPM's 10th General Conference on Weights and Measures (CGPM) in 1954 defined one standard atmosphere to equal precisely 1,013,250 dynes per square centimeter (101.325 kPa).[6]

[P5] (from Fahrenheit - Wikipedia)
Fahrenheit soon after observed that water boils at about 212 degrees using this scale.[21] The use of the freezing and boiling points of water as thermometer fixed reference points became popular following the work of Anders Celsius, and these fixed points were adopted by a committee of the Royal Society led by Henry Cavendish in 1776–77.[22][23] Under this system, the Fahrenheit scale is redefined slightly so that the freezing point of water was exactly 32 °F, and the boiling point was exactly 212 °F, or 180 degrees higher. It is for this reason that normal human body temperature is approximately 98.6 °F (oral temperature) on the revised scale (whereas it was 90° on Fahrenheit's multiplication of Rømer, and 96° on his original scale).[24]

[P6] (from Fahrenheit - Wikipedia)
Historically, on the Fahrenheit scale the freezing point of water was 32 °F, and the boiling point was 212 °F (at standard atmospheric pressure). This put the boiling and freezing points of water 180 degrees apart.[11] Therefore, a degree on the Fahrenheit scale was 1⁄180 of the interval between the freezing point and the boiling point. On the Celsius scale, the freezing and boiling points of water were originally defined to be 100 degrees apart. A temperature interval of 1 °F was equal to an interval of 5⁄9 degrees Celsius. With the Fahrenheit and Celsius scales now both defined by the kelvin, this relationship was preserved, a temperature interval of 1 °F being equal to an interval of 5⁄9 K and of 5⁄9 °C. The Fahrenheit and Celsius scales intersect numerically at −40 in the respective unit (i.e., −40 °F corresponds to −40 °C).

[P7] (from Boiling point - Wikipedia)
There are two conventions regarding the standard boiling point of water: The normal boiling point is commonly given as 100 °C (212 °F) (actually 99.97 °C (211.9 °F) following the thermodynamic definition of the Celsius scale based on the kelvin) at a pressure of 1 atm (101.325 kPa). The IUPAC-recommended standard boiling point of water at a standard pressure of 100 kPa (1 bar)[7] is 99.61 °C (211.3 °F).[6][8] For comparison, on top of Mount Everest, at 8,848 m (29,029 ft) elevation, the pressure is about 34 kPa (255 Torr)[9] and the boiling point of water is 71 °C (160 °F).[10] The Celsius temperature scale was defined until 1954 by two points: 0 °C being defined by the water freezing point and 100 °C being defined by the water boiling point at standard atmospheric pressure.

[P8] (from NASA Salinity: Learn More (Detail))
Properties of Fresh & Sea Water
 Source: NASA Aquarius
[12-Feb-2010] Liquid water (H2O) is often perceived to be pretty ordinary as it is transparent, odorless, tasteless and ubiquitous. Water is unique in that it is the only natural substance that is found in all three states - liquid, solid (ice), and gas (steam) - at the temperatures normally found on Earth. Earth's water is constantly interacting, changing, and in movement. Water freezes at 32° Fahrenheit (F) and boils at 212°F (at sea level). In fact, water's freezing and boiling points are the baseline with which temperature is measured: 0° on the Celsius scale is water's freezing point, and 100° is water's boiling point. Water is unusual in that the solid form, ice, is less dense than the liquid form, which is why ice floats.

````

## Errors and warnings

- search tavily (boiling point water sea level degrees Fahrenheit): HTTPStatusError Client error '432 ' for url 'https://api.tavily.com/search'
For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432
- search tavily (What is the boiling point of water at sea level in degrees F): HTTPStatusError Client error '432 ' for url 'https://api.tavily.com/search'
For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432

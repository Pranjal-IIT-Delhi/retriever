# fact-apollo

**Question:** In what year did Apollo 11 land on the Moon?

Category: fact · as_of: - · mode rounds, budget standard
The system assumes you cache the prompt and schema where you host the model. Tokens: 1400 of question material; fixed apart, not in that count: system prompt 552 + schema 1782 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)).
Model requests stopped before sending: 1. Seconds: 31.9.

## Queries

1. In what year did Apollo 11 land on the Moon?
2. Apollo 11 land Moon

## Search calls

| provider | query | outcome | results | seconds | error |
|---|---|---|---|---|---|
| exa | Apollo 11 land Moon | results | 6 | 0.875 |  |
| exa | In what year did Apollo 11 land on the Moon? | results | 6 | 1.063 |  |
| tavily | Apollo 11 land Moon | results | 6 | 1.157 |  |
| tavily | In what year did Apollo 11 land on the Moon? | results | 6 | 1.61 |  |
| jina | In what year did Apollo 11 land on the Moon? | results | 6 | 1.657 |  |
| jina | Apollo 11 land Moon | results | 6 | 3.594 |  |
| wikipedia | In what year did Apollo 11 land on the Moon? | results | 6 | 13.047 |  |
| wikipedia | Apollo 11 land Moon | results | 6 | 19.141 |  |

Retries after rate limits: 0.

## Pages picked

| rank | verdict | site | title | note | url |
|---|---|---|---|---|---|
| 1 | read | en.wikipedia.org | Apollo 11 |  | https://en.wikipedia.org/wiki/Apollo_11 |
| 2 | not needed | baike.baidu.com | Apollo 11（the first successful human mission to land on the Moon）_Baiduwiki |  | https://baike.baidu.com/en/item/Apollo%2011/1448067 |
| 3 | read | nasa.gov | Apollo 11 |  | https://www.nasa.gov/mission/apollo-11/ |
| 4 | read | airandspace.si.edu | Apollo 11 Timeline |  | https://airandspace.si.edu/explore/stories/apollo-missions/apollo-11-moon-landing/apollo-11-timeline |
| 5 | not needed | nssdc.gsfc.nasa.gov | Apollo 11 |  | https://nssdc.gsfc.nasa.gov/planetary/lunar/apollo11info.html |
| 6 | read | airandspace.si.edu | Apollo 11: The Moon Landing |  | https://airandspace.si.edu/explore/stories/apollo-11-moon-landing |
| 7 | read | starchild.gsfc.nasa.gov | StarChild: Apollo 11 |  | https://starchild.gsfc.nasa.gov/docs/StarChild/space_level2/apollo11.html |
| 8 | read | nasa.gov | Explorers on the Moon: Apollo 11 Landing - NASA |  | https://www.nasa.gov/image-article/explorers-on-the-moon-apollo-11-landing/ |
| 9 | read | en.wikipedia.org | Third-party evidence for Apollo Moon landings |  | https://en.wikipedia.org/wiki/Third-party_evidence_for_Apollo_Moon_landings |

## Search results not picked

(none)

## Passages selected

Finding: error APIStatusError: Error code: 418 - round input dump: not sent to a model

### P1: Apollo 11 - Wikipedia (55 words)

https://en.wikipedia.org/wiki/Apollo_11  

````text
Apollo 11 (July 16–24, 1969) was the American spaceflight that first landed humans on the Moon, and the fifth crewed mission of NASA's Apollo program. The mission was crewed by Commander Neil Armstrong, Command Module Pilot Michael Collins, and Lunar Module Pilot Edwin "Buzz" Aldrin, all of whom were on their second and final spaceflight.
````

### P2: Apollo 11 - Wikipedia (132 words)

https://en.wikipedia.org/wiki/Apollo_11  

````text
Apollo 11 was the culmination of the Space Race, a geopolitical competition between the United States and the Soviet Union rooted in Cold War rivalry. It fulfilled a national goal set by President John F. Kennedy in May 1961, who had challenged the United States to land a man on the Moon and return him safely before the end of the decade. The program overcame a severe setback with the fatal Apollo 1 launchpad fire in January 1967 and drew on technologies developed through the preceding Mercury and Gemini programs. The Soviet Union, despite early leads in spaceflight, was unable to match the Saturn V rocket, and its uncrewed lunar probe Luna 15 crashed on the Moon on July 21, while Neil Armstrong and Buzz Aldrin were still on the lunar surface.
````

### P3: Apollo 11 - NASA (133 words)

https://www.nasa.gov/mission/apollo-11/  

````text
Apollo 11 Footsteps
The Lunar Reconnaissance Orbiter Camera, or LROC, captured high resolution black and white images and moderate resolution multi-spectral images of the lunar surface. These images are used to recreate the Apollo 11 surface traverse on July 20, 1969.

Apollo by the Numbers
An extensive statistical reference with details for each of the Apollo missions.

More Apollo Resources
Find materials for students and educators, 3D printing files, details on the samples collected from the Moon, and more!
Apollo 11 Articles
Read about the details of this landmark mission to the Moon.

In September 1969, celebrations continued to mark the successful first human Moon landing two months earlier, and NASA prepared for the next visit to the Moon. The hometowns of the Apollo 11 astronauts held parades in their honor, the postal…
````

### P4: Explorers on the Moon: Apollo 11 Landing - NASA (159 words)

https://www.nasa.gov/image-article/explorers-on-the-moon-apollo-11-landing/  

````text
On July 20, 1969, astronauts Neil Armstrong and Buzz Aldrin landed on the Moon in the lunar module “Eagle.” Afterward, Aldrin posed for this photo, taken by Armstrong, beside the United States flag.
The Apollo 11 mission’s main goal was to perform a crewed lunar landing and return to Earth. The crew also conducted scientific exploration of the Moon’s surface and deployed a television camera to transmit signals to Earth. Armstrong and Aldrin spent 21 hours and 36 minutes on the Moon. They explored the surface, took extensive photographs of the lunar terrain and each other, and collected lunar surface samples.
The two moonwalkers left behind commemorative medallions bearing the names of the three Apollo 1 astronauts who lost their lives in a launch pad fire, and two cosmonauts who also died in accidents, on the lunar surface. Also left on the Moon were several tokens of world peace.
See more photos from this historic mission.
Image credit: NASA
````

### P5: Apollo 11: The Moon Landing (146 words)

https://airandspace.si.edu/explore/stories/apollo-11-moon-landing  

````text
In 1962, just four years after the National Aeronautics and Space Administration was created as a federal agency, James Webb established NASA’s Artist’s Cooperation Program. Webb hoped that the agency’s commission of fine art would help communicate the cultural significance of the space program’s initial advancements.
Alma Thomas painted abstractions inspired by moments—from nature viewed through her living room windows to the Apollo Moon landings witnessed on the television screen.
Artist Mitchell Jamieson after he observed the return of the Apollo 11 astronauts in 1969.
Exhibition
The gallery shows how an extraordinary combination of motivations, resources, and technologies made it possible for humans to walk on the Moon—and how and why we are going back today.
From big and iconic artifacts like the Command Module Columbia, to fascinating lesser-known artifacts like checklists and Michael Collins’ sunglasses, explore Apollo 11 through our collections.
STEM in 30 Episode
````

### P6: Apollo 11 - NASA (87 words)

https://www.nasa.gov/mission/apollo-11/  

````text
On Aug. 10, 1969, Apollo 11 astronauts Neil A. Armstrong, Michael Collins, and Edwin E. “Buzz” Aldrin completed their 21-day quarantine after returning from the Moon. The historic nature of their mission resulted in a very busy postflight schedule for…

“Houston, Tranquility Base here, the Eagle has landed.” “That’s one small step for [a] man, one giant leap for mankind.” “Magnificent desolation.” Three phrases that recall humanity’s first landing on and exploration of the lunar surface. In July 1969, Apollo…
Apollo 11










Discover More Topics From NASA
````

### P7: Apollo 11 - NASA (123 words)

https://www.nasa.gov/mission/apollo-11/  

````text
Apollo 11
The primary objective of Apollo 11 was to complete a national goal set by President John F. Kennedy on May 25, 1961: perform a crewed lunar landing and return to Earth.
Mission Type
astronauts
Launch
SPLASHDOWN
Neil Armstrong
First human to set foot on the Moon.
Neil A. Armstrong is probably best known as the commander for the Apollo 11 mission. He joined NASA’s predecessor, the NACA, as an aeronautical research scientist and pilot in 1955. Armstrong was one of nine men chosen of NASA’s second astronaut group in 1962, and flew to space on the Gemini 8 mission in 1966 before being assigned to the Apollo 11 mission.

Edwin “Buzz” Aldrin
The second human to set foot on the Moon
````

### P8: Apollo 11: The Moon Landing (125 words)

https://airandspace.si.edu/explore/stories/apollo-11-moon-landing  

````text
July 16, 1969
A Saturn V rocket carrying the three Apollo 11 astronauts blasted off from Cape Kennedy. Over a million spectators, including Vice President Spiro Agnew and former President Lyndon Johnson, came to watch the lift off.
July 20, 1969
After four days traveling to the Moon, the Lunar Module Eagle, carrying Neil Armstrong and Buzz Aldrin landed on the Moon.
Neil Armstrong exited the spacecraft and became the first human to walk on the moon. As an estimated 650 million people watched, Armstrong proclaimed "That's one small step for man, one giant leap for mankind."
Michael Collins stayed aboard the Command Module Columbia, serving as a communications link and photographing the lunar surface.
Apollo 11 Landing Site
00.67408° N latitude, 23.47297° E longitude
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
In what year did Apollo 11 land on the Moon?

ANSWER SO FAR:
(none yet)

FACTS ALREADY VERIFIED:
(none yet)

PASSAGES:
[P1] (from Apollo 11 - Wikipedia)
Apollo 11 (July 16–24, 1969) was the American spaceflight that first landed humans on the Moon, and the fifth crewed mission of NASA's Apollo program. The mission was crewed by Commander Neil Armstrong, Command Module Pilot Michael Collins, and Lunar Module Pilot Edwin "Buzz" Aldrin, all of whom were on their second and final spaceflight.

[P2] (from Apollo 11 - Wikipedia)
Apollo 11 was the culmination of the Space Race, a geopolitical competition between the United States and the Soviet Union rooted in Cold War rivalry. It fulfilled a national goal set by President John F. Kennedy in May 1961, who had challenged the United States to land a man on the Moon and return him safely before the end of the decade. The program overcame a severe setback with the fatal Apollo 1 launchpad fire in January 1967 and drew on technologies developed through the preceding Mercury and Gemini programs. The Soviet Union, despite early leads in spaceflight, was unable to match the Saturn V rocket, and its uncrewed lunar probe Luna 15 crashed on the Moon on July 21, while Neil Armstrong and Buzz Aldrin were still on the lunar surface.

[P3] (from Apollo 11 - NASA)
Apollo 11 Footsteps
The Lunar Reconnaissance Orbiter Camera, or LROC, captured high resolution black and white images and moderate resolution multi-spectral images of the lunar surface. These images are used to recreate the Apollo 11 surface traverse on July 20, 1969.

Apollo by the Numbers
An extensive statistical reference with details for each of the Apollo missions.

More Apollo Resources
Find materials for students and educators, 3D printing files, details on the samples collected from the Moon, and more!
Apollo 11 Articles
Read about the details of this landmark mission to the Moon.

In September 1969, celebrations continued to mark the successful first human Moon landing two months earlier, and NASA prepared for the next visit to the Moon. The hometowns of the Apollo 11 astronauts held parades in their honor, the postal…

[P4] (from Explorers on the Moon: Apollo 11 Landing - NASA)
On July 20, 1969, astronauts Neil Armstrong and Buzz Aldrin landed on the Moon in the lunar module “Eagle.” Afterward, Aldrin posed for this photo, taken by Armstrong, beside the United States flag.
The Apollo 11 mission’s main goal was to perform a crewed lunar landing and return to Earth. The crew also conducted scientific exploration of the Moon’s surface and deployed a television camera to transmit signals to Earth. Armstrong and Aldrin spent 21 hours and 36 minutes on the Moon. They explored the surface, took extensive photographs of the lunar terrain and each other, and collected lunar surface samples.
The two moonwalkers left behind commemorative medallions bearing the names of the three Apollo 1 astronauts who lost their lives in a launch pad fire, and two cosmonauts who also died in accidents, on the lunar surface. Also left on the Moon were several tokens of world peace.
See more photos from this historic mission.
Image credit: NASA

[P5] (from Apollo 11: The Moon Landing)
In 1962, just four years after the National Aeronautics and Space Administration was created as a federal agency, James Webb established NASA’s Artist’s Cooperation Program. Webb hoped that the agency’s commission of fine art would help communicate the cultural significance of the space program’s initial advancements.
Alma Thomas painted abstractions inspired by moments—from nature viewed through her living room windows to the Apollo Moon landings witnessed on the television screen.
Artist Mitchell Jamieson after he observed the return of the Apollo 11 astronauts in 1969.
Exhibition
The gallery shows how an extraordinary combination of motivations, resources, and technologies made it possible for humans to walk on the Moon—and how and why we are going back today.
From big and iconic artifacts like the Command Module Columbia, to fascinating lesser-known artifacts like checklists and Michael Collins’ sunglasses, explore Apollo 11 through our collections.
STEM in 30 Episode

[P6] (from Apollo 11 - NASA)
On Aug. 10, 1969, Apollo 11 astronauts Neil A. Armstrong, Michael Collins, and Edwin E. “Buzz” Aldrin completed their 21-day quarantine after returning from the Moon. The historic nature of their mission resulted in a very busy postflight schedule for…

“Houston, Tranquility Base here, the Eagle has landed.” “That’s one small step for [a] man, one giant leap for mankind.” “Magnificent desolation.” Three phrases that recall humanity’s first landing on and exploration of the lunar surface. In July 1969, Apollo…
Apollo 11










Discover More Topics From NASA

[P7] (from Apollo 11 - NASA)
Apollo 11
The primary objective of Apollo 11 was to complete a national goal set by President John F. Kennedy on May 25, 1961: perform a crewed lunar landing and return to Earth.
Mission Type
astronauts
Launch
SPLASHDOWN
Neil Armstrong
First human to set foot on the Moon.
Neil A. Armstrong is probably best known as the commander for the Apollo 11 mission. He joined NASA’s predecessor, the NACA, as an aeronautical research scientist and pilot in 1955. Armstrong was one of nine men chosen of NASA’s second astronaut group in 1962, and flew to space on the Gemini 8 mission in 1966 before being assigned to the Apollo 11 mission.

Edwin “Buzz” Aldrin
The second human to set foot on the Moon

[P8] (from Apollo 11: The Moon Landing)
July 16, 1969
A Saturn V rocket carrying the three Apollo 11 astronauts blasted off from Cape Kennedy. Over a million spectators, including Vice President Spiro Agnew and former President Lyndon Johnson, came to watch the lift off.
July 20, 1969
After four days traveling to the Moon, the Lunar Module Eagle, carrying Neil Armstrong and Buzz Aldrin landed on the Moon.
Neil Armstrong exited the spacecraft and became the first human to walk on the moon. As an estimated 650 million people watched, Armstrong proclaimed "That's one small step for man, one giant leap for mankind."
Michael Collins stayed aboard the Command Module Columbia, serving as a communications link and photographing the lunar surface.
Apollo 11 Landing Site
00.67408° N latitude, 23.47297° E longitude

````

## Errors and warnings

(none)

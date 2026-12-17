# exp-sky

**Question:** Why is the sky blue?

Category: explain · as_of: - · mode rounds, budget standard
The system assumes you cache the prompt and schema where you host the model. Tokens: 1017 of question material; fixed apart, not in that count: system prompt 552 + schema 1782 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)).
Model requests stopped before sending: 1. Seconds: 16.0.

## Queries

1. Why is the sky blue?
2. sky blue

## Search calls

| provider | query | outcome | results | seconds | error |
|---|---|---|---|---|---|
| tavily | Why is the sky blue? | HTTPStatusError |  | 0.484 | Client error '432 ' for url 'https://api.tavily.com/search' For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432 |
| tavily | sky blue | HTTPStatusError |  | 0.515 | Client error '432 ' for url 'https://api.tavily.com/search' For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432 |
| exa | Why is the sky blue? | results | 6 | 0.968 |  |
| exa | sky blue | results | 6 | 1.078 |  |
| jina | sky blue | results | 6 | 2.312 |  |
| jina | Why is the sky blue? | results | 6 | 3.203 |  |
| wikipedia | Why is the sky blue? | results | 6 | 4.312 |  |
| wikipedia | sky blue | results | 6 | 10.406 |  |

Retries after rate limits: 0.

## Pages picked

| rank | verdict | site | title | note | url |
|---|---|---|---|---|---|
| 1 | read | rmg.co.uk | Why is the sky blue? \| Royal Observatory |  | https://www.rmg.co.uk/stories/space-astronomy/why-sky-blue |
| 2 | read | spaceplace.nasa.gov | Why Is the Sky Blue? \| NASA Space Place – NASA Science for Kids |  | https://spaceplace.nasa.gov/blue-sky/en/ |
| 3 | read | stellarhistory.com | Why is the Sky Blue? Simple Explanation & Science Behind It |  | https://www.stellarhistory.com/why-is-the-sky-blue |
| 4 | read | nesdis.noaa.gov | Why Is the Sky Blue? - NESDIS - NOAA |  | https://www.nesdis.noaa.gov/about/k-12-education/atmosphere/why-the-sky-blue |
| 5 | duplicate | spaceplace.nasa.gov | Why Is the Sky Blue? | same page as https://spaceplace.nasa.gov/blue-sky/en/ | https://spaceplace.nasa.gov/blue-sky/ |
| 6 | read | dazepuzzle.com | Sky-blue NYT Crossword Clue - November 2 2025 |  | https://dazepuzzle.com/sky-blue-nyt-crossword-clue/ |
| 7 | read | color.adobe.com | Sky Blue Color Meaning \| Adobe Express |  | https://color.adobe.com/meanings/sky-blue |
| 8 | read | en.wikipedia.org | Sky blue |  | https://en.wikipedia.org/wiki/Sky_blue |
| 9 | blocked | dictionary.cambridge.org | SKY BLUE \| definition in the Cambridge English Dictionary | HTTP 403 | https://dictionary.cambridge.org/us/dictionary/english/sky-blue |
| 10 | read | en.wikipedia.org | Sky Blue Sky |  | https://en.wikipedia.org/wiki/Sky_Blue_Sky |

## Search results not picked

(none)

## Passages selected

Finding: error APIStatusError: Error code: 418 - round input dump: not sent to a model

### P1: Why is the Sky Blue? Simple Explanation & Science Behind It (73 words)

https://www.stellarhistory.com/why-is-the-sky-blue  

````text
The color of the sky is a beautiful result of how sunlight interacts with the atmosphere. Here on Earth, Rayleigh scattering causes the sky to appear blue during the day, and as the sun sets, we get stunning reds, oranges, and yellows. On other planets, different atmospheric compositions give us a variety of sky colors. It’s a reminder of the fascinating science behind the everyday wonders of our world and the universe beyond.
````

### P2: Why is the Sky Blue? Simple Explanation & Science Behind It (168 words)

https://www.stellarhistory.com/why-is-the-sky-blue  

````text
Why is the sky blue? The short answer
The quick answer: Sunlight scatters as it passes through Earth's atmosphere, and blue light, which has a shorter wavelength, scatters more than other colors. This scattering of light is called Rayleigh scattering, and it's why we see the sky as blue.
Why is the sky blue? The long answer
The sun emits white light, which is actually a mix of all the colors of the rainbow. When this light reaches Earth, it encounters the atmosphere, filled with tiny gas molecules and particles. As light hits these particles, it scatters in different directions, a process known as Rayleigh scattering.
Why blue? The reason we see blue has to do with the wavelength of light. Blue light has a shorter wavelength than colors like red or yellow. Because of this, it gets scattered in all directions much more easily. Meanwhile, colors with longer wavelengths, like red and orange, pass through the atmosphere with less scattering. This makes blue light dominate the sky.
````

### P3: Sky blue - Wikipedia (18 words)

https://en.wikipedia.org/wiki/Sky_blue  

````text
Displayed at right is the web colour light sky blue. It is close in shade to baby blue.
````

### P4: Sky blue - Wikipedia (9 words)

https://en.wikipedia.org/wiki/Sky_blue  

````text
Displayed at right is the colour vivid sky blue.
````

### P5: Sky blue - Wikipedia (154 words)

https://en.wikipedia.org/wiki/Sky_blue  

````text
[18] It is the colour of the sky with optimal visibility, when it is clear, perfectly or near-perfectly cloudless and sunny with an optimal quantity of humidity, absence or optimal quantity of atmospheric dust, aerosol/particulates with a good or at least moderate AIQ (Air Quality Index),[19][20] absence of mist, haze, resulting in a good diffusion of light blue without saturation, which causes the prevalence of the white or of the warm colours of sunrise and sunset; in these excellent conditions, it is possible to see Celeste and its variations[21][22][23][24] perpendicularly to the Sun, toward the horizon, where the sunlight is maximum as the sky is directly illuminated, and these shades merge with the golden light of solar rays and the white of the horizon, both in the morning and afternoon, or even across the entire region between the star and the horizon, when the star is high, relatively next to solar or true noon.
````

### P6: Why is the sky blue? (120 words)

https://www.rmg.co.uk/stories/space-astronomy/why-sky-blue  

````text
It’s a common misconception that the sky is blue because it reflects the blue of the seas and oceans.
In fact, it’s the Earth's atmosphere, and a process known as 'scattering', that causes our skies to be blue.
Learn more with astronomers at the Royal Observatory Greenwich.
Why is the sky blue?
Here's the short answer...
As white light passes through our atmosphere, tiny air molecules cause it to ‘scatter’.
The scattering caused by these tiny air molecules (known as Rayleigh scattering) increases as the wavelength of light decreases.
Violet and blue light have the shortest wavelengths and red light has the longest.
Therefore, blue light is scattered more than red light and the sky appears blue during the day.
````

### P7: Why Is the Sky Blue? (32 words)

https://spaceplace.nasa.gov/blue-sky/en/  

````text
The top image shows the orange-colored Martian sky during the daytime and the bottom image shows the blue-tinted sky at sunset. Both images were captured by NASA’s Mars Pathfinder Lander. Credit: NASA/JPL
````

### P8: Why Is the Sky Blue? (142 words)

https://www.nesdis.noaa.gov/about/k-12-education/atmosphere/why-the-sky-blue  

````text
The Short Answer
Gases and particles in Earth's atmosphere scatter sunlight in all directions. Blue light is scattered more than other colors because it travels as shorter, smaller waves. This is why we see a blue sky most of the time.
Like most curious people, you have probably asked at some time, “Why is the sky blue?” Or if you saw a beautiful sunset or sunrise, you might have asked, “Why is the sky red?”
It’s so obvious that the sky is blue, you might think the reasons would be just as obvious. They aren’t! Of all the colors of the rainbow, why blue?
 
Credit: NOAA/JPL-Caltech
Couldn’t the sky just as easily be green? Or yellow? When we see a rainbow, we do see green and yellow in the sky, as well as blue, violet, orange, yellow, red, and everything in between.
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
Why is the sky blue?

ANSWER SO FAR:
(none yet)

FACTS ALREADY VERIFIED:
(none yet)

PASSAGES:
[P1] (from Why is the Sky Blue? Simple Explanation & Science Behind It)
The color of the sky is a beautiful result of how sunlight interacts with the atmosphere. Here on Earth, Rayleigh scattering causes the sky to appear blue during the day, and as the sun sets, we get stunning reds, oranges, and yellows. On other planets, different atmospheric compositions give us a variety of sky colors. It’s a reminder of the fascinating science behind the everyday wonders of our world and the universe beyond.

[P2] (from Why is the Sky Blue? Simple Explanation & Science Behind It)
Why is the sky blue? The short answer
The quick answer: Sunlight scatters as it passes through Earth's atmosphere, and blue light, which has a shorter wavelength, scatters more than other colors. This scattering of light is called Rayleigh scattering, and it's why we see the sky as blue.
Why is the sky blue? The long answer
The sun emits white light, which is actually a mix of all the colors of the rainbow. When this light reaches Earth, it encounters the atmosphere, filled with tiny gas molecules and particles. As light hits these particles, it scatters in different directions, a process known as Rayleigh scattering.
Why blue? The reason we see blue has to do with the wavelength of light. Blue light has a shorter wavelength than colors like red or yellow. Because of this, it gets scattered in all directions much more easily. Meanwhile, colors with longer wavelengths, like red and orange, pass through the atmosphere with less scattering. This makes blue light dominate the sky.

[P3] (from Sky blue - Wikipedia)
Displayed at right is the web colour light sky blue. It is close in shade to baby blue.

[P4] (from Sky blue - Wikipedia)
Displayed at right is the colour vivid sky blue.

[P5] (from Sky blue - Wikipedia)
[18] It is the colour of the sky with optimal visibility, when it is clear, perfectly or near-perfectly cloudless and sunny with an optimal quantity of humidity, absence or optimal quantity of atmospheric dust, aerosol/particulates with a good or at least moderate AIQ (Air Quality Index),[19][20] absence of mist, haze, resulting in a good diffusion of light blue without saturation, which causes the prevalence of the white or of the warm colours of sunrise and sunset; in these excellent conditions, it is possible to see Celeste and its variations[21][22][23][24] perpendicularly to the Sun, toward the horizon, where the sunlight is maximum as the sky is directly illuminated, and these shades merge with the golden light of solar rays and the white of the horizon, both in the morning and afternoon, or even across the entire region between the star and the horizon, when the star is high, relatively next to solar or true noon.

[P6] (from Why is the sky blue?)
It’s a common misconception that the sky is blue because it reflects the blue of the seas and oceans.
In fact, it’s the Earth's atmosphere, and a process known as 'scattering', that causes our skies to be blue.
Learn more with astronomers at the Royal Observatory Greenwich.
Why is the sky blue?
Here's the short answer...
As white light passes through our atmosphere, tiny air molecules cause it to ‘scatter’.
The scattering caused by these tiny air molecules (known as Rayleigh scattering) increases as the wavelength of light decreases.
Violet and blue light have the shortest wavelengths and red light has the longest.
Therefore, blue light is scattered more than red light and the sky appears blue during the day.

[P7] (from Why Is the Sky Blue?)
The top image shows the orange-colored Martian sky during the daytime and the bottom image shows the blue-tinted sky at sunset. Both images were captured by NASA’s Mars Pathfinder Lander. Credit: NASA/JPL

[P8] (from Why Is the Sky Blue?)
The Short Answer
Gases and particles in Earth's atmosphere scatter sunlight in all directions. Blue light is scattered more than other colors because it travels as shorter, smaller waves. This is why we see a blue sky most of the time.
Like most curious people, you have probably asked at some time, “Why is the sky blue?” Or if you saw a beautiful sunset or sunrise, you might have asked, “Why is the sky red?”
It’s so obvious that the sky is blue, you might think the reasons would be just as obvious. They aren’t! Of all the colors of the rainbow, why blue?
 
Credit: NOAA/JPL-Caltech
Couldn’t the sky just as easily be green? Or yellow? When we see a rainbow, we do see green and yellow in the sky, as well as blue, violet, orange, yellow, red, and everything in between.

````

## Errors and warnings

- search tavily (Why is the sky blue?): HTTPStatusError Client error '432 ' for url 'https://api.tavily.com/search'
For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432
- search tavily (sky blue): HTTPStatusError Client error '432 ' for url 'https://api.tavily.com/search'
For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432

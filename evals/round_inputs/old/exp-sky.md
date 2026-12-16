# exp-sky

**Question:** Why is the sky blue?

Category: explain · as_of: - · mode rounds, budget standard
The system assumes you cache the prompt and schema where you host the model. Tokens: 1477 of question material; fixed apart, not in that count: system prompt 552 + schema 1782 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)).
Model requests stopped before sending: 1. Seconds: 10.0.

## Queries

1. Why is the sky blue?
2. sky blue

## Search calls

| provider | query | outcome | results | seconds | error |
|---|---|---|---|---|---|
| wikipedia | Why is the sky blue? | results | 6 | 0.891 |  |
| tavily | Why is the sky blue? | results | 6 | 1.172 |  |
| exa | sky blue | results | 6 | 1.188 |  |
| tavily | sky blue | results | 6 | 1.219 |  |
| exa | Why is the sky blue? | results | 6 | 1.266 |  |
| wikipedia | sky blue | results | 6 | 1.328 |  |
| jina | sky blue | results | 6 | 1.906 |  |
| jina | Why is the sky blue? | results | 6 | 2.734 |  |

Retries after rate limits: 0.

## Pages picked

| rank | verdict | site | title | note | url |
|---|---|---|---|---|---|
| 1 | read | nesdis.noaa.gov | Why Is the Sky Blue? \| NESDIS \| National Environmental Satellite, Data, and Information Service |  | https://www.nesdis.noaa.gov/about/k-12-education/atmosphere/why-the-sky-blue |
| 2 | read | rmg.co.uk | Why is the sky blue? \| Royal Observatory |  | https://www.rmg.co.uk/stories/space-astronomy/why-sky-blue |
| 3 | read | spaceplace.nasa.gov | Why Is the Sky Blue? \| NASA Space Place – NASA Science for Kids |  | https://spaceplace.nasa.gov/blue-sky/en/ |
| 4 | duplicate | spaceplace.nasa.gov | Why Is the Sky Blue? | same page as https://spaceplace.nasa.gov/blue-sky/en/ | https://spaceplace.nasa.gov/blue-sky/ |
| 5 | read | factually.co | Is the sky blue? |  | https://factually.co/fact-checks/science/why-is-the-sky-blue-explained-rayleigh-scattering-conditions-8f3ec7 |
| 6 | duplicate | factually.co | Is the sky blue? | same page as https://factually.co/fact-checks/science/why-is-the-sky-blue-explained-rayleigh-scattering-conditions-8f3ec7 | https://factually.co/fact-checks/science/why-is-the-sky-blue-explained-562495 |
| 7 | read | whyverse.app | Why Does the Sky Appear Blue? |  | https://whyverse.app/nature/atmospheric/why-does-the-sky-appear-blue |
| 8 | read | color.adobe.com | Sky Blue Color Meaning \| Adobe Express |  | https://color.adobe.com/meanings/sky-blue |
| 9 | read | en.wikipedia.org | Sky blue |  | https://en.wikipedia.org/wiki/Sky_blue |
| 10 | read | figma.com | Sky Blue Color: Hex Code, Palettes & Meaning |  | https://www.figma.com/colors/sky-blue/ |
| 11 | read | en.wikipedia.org | Sky Blue Sky |  | https://en.wikipedia.org/wiki/Sky_Blue_Sky |

## Search results not picked

(none)

## Passages selected

Finding: error APIStatusError: Error code: 418 - round input dump: not sent to a model

### P1: Is the sky blue? (166 words)

https://factually.co/fact-checks/science/why-is-the-sky-blue-explained-rayleigh-scattering-conditions-8f3ec7  

````text
Is the sky blue?
This article may be outdated. Consider refreshing it to get the most current information.
Executive summary
The sky appears blue to human observers because molecules in Earth’s atmosphere scatter short-wavelength (blue and violet) sunlight much more strongly than long wavelengths; our eyes and the Sun’s spectrum make the scattered light look blue (see NASA and UCAR explanations) [1] [2]. This color varies—near the horizon, with aerosols, at sunset, or on other planets—because scattering path length and particles change which wavelengths reach our eyes [3] [2] [1].
1. Why scientists say “the sky is blue”: Rayleigh scattering in plain language
Physicists attribute daytime sky color to Rayleigh scattering: sunlight is white but composed of many wavelengths, and air molecules (mostly nitrogen and oxygen) scatter shorter wavelengths—blue and violet—far more efficiently than red; since our eyes register blue more strongly and the Sun emits relatively less violet, the scattered light appears blue (NASA Space Place; UCAR Center for Science Education; NOAA) [1] [2] [3].
````

### P2: Sky Blue Color: Hex Code, Palettes & Meaning \| Figma (142 words)

https://www.figma.com/colors/sky-blue/  

````text
Sky blue symbolizes peace and serenity. With its soft blend of blue and white, this color conveys the serenity of a beautiful day. Sky blue is often considered an optimistic color, evoking clear skies and open seas.
In color psychology, sky blue inspires loyalty, trust, and innovation. It is also calming and soothing and can inspire feelings of relaxation and hopefulness.
In UI design, sky blue may be an effective background color to encourage focus and relaxation. You can also pair it with similar bright colors to inspire creativity. Creating contrast with sky blue can improve readability in a pleasant, refreshing palette.
The first recorded use of sky blue comes from 1681, referring to the color of a clear sky. While this was the first time the term appeared, the color of the sky has likely captivated human cultures for much longer.
````

### P3: Why Does the Sky Appear Blue? (32 words)

https://whyverse.app/nature/atmospheric/why-does-the-sky-appear-blue  

````text
The blue sky reflects a fundamental harmony between celestial physics and human sensory biology. Molecular Rayleigh scattering paints our planetary canopy blue, providing a constant visual reminder of Earth's protective atmospheric envelope.
````

### P4: Why Does the Sky Appear Blue? (135 words)

https://whyverse.app/nature/atmospheric/why-does-the-sky-appear-blue  

````text
Why Does the Sky Appear Blue?
The Short AnswerThe sky appears blue because molecules in Earth's atmosphere scatter short blue wavelengths of sunlight in all directions through Rayleigh scattering.
The sky appears blue because gas molecules in Earth's atmosphere scatter the shorter blue wavelengths of incoming sunlight in all directions far more efficiently than longer red wavelengths through a process known as Rayleigh scattering. This preferential dispersion distributes blue photons across the celestial sphere, illuminating the sky with its characteristic azure hue.
Sunlight traveling through space represents electromagnetic radiation composed of all visible colors mixed together, appearing nearly pure white to the human eye. Optics research conducted by NASA demonstrates that this white light spans a continuous spectrum ranging from long red wavelengths at seven hundred nanometers to short violet wavelengths near four hundred nanometers.
````

### P5: Is the sky blue? (138 words)

https://factually.co/fact-checks/science/why-is-the-sky-blue-explained-rayleigh-scattering-conditions-8f3ec7  

````text
4. Aerosols, pollution and local factors that change sky color
Aerosols—sea salt, dust, volcanic ash or pollution—scatter and absorb light differently from tiny air molecules. More aerosols tend to mute or shift the blue toward paler tones, and can intensify reds at sunrise/sunset; regional and seasonal aerosol differences explain why sky color varies around the world (UCAR) [2].
5. Counterexamples: when the sky isn’t blue (and why)
The sky can be grey, white, orange, or reddish: clouds and large water droplets scatter all visible wavelengths similarly (giving white/grey clouds), and dense aerosols or smoke can tint the sky orange or brown. On Mars, because of its dust, daytime skies can be reddish or show a blue rim near the Sun at dusk—demonstrating the role of atmosphere composition and particle size in setting color (NASA; Royal Observatory) [1] [8].
````

### P6: Sky blue - Wikipedia (154 words)

https://en.wikipedia.org/wiki/Sky_blue  

````text
[18] It is the colour of the sky with optimal visibility, when it is clear, perfectly or near-perfectly cloudless and sunny with an optimal quantity of humidity, absence or optimal quantity of atmospheric dust, aerosol/particulates with a good or at least moderate AIQ (Air Quality Index),[19][20] absence of mist, haze, resulting in a good diffusion of light blue without saturation, which causes the prevalence of the white or of the warm colours of sunrise and sunset; in these excellent conditions, it is possible to see Celeste and its variations[21][22][23][24] perpendicularly to the Sun, toward the horizon, where the sunlight is maximum as the sky is directly illuminated, and these shades merge with the golden light of solar rays and the white of the horizon, both in the morning and afternoon, or even across the entire region between the star and the horizon, when the star is high, relatively next to solar or true noon.
````

### P7: Why is the sky blue? (120 words)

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

### P8: Is the sky blue? (172 words)

https://factually.co/fact-checks/science/why-is-the-sky-blue-explained-rayleigh-scattering-conditions-8f3ec7  

````text
6. Perception matters: why “violet” isn’t the dominant color even if it’s scattered strongly
Although violet is scattered even more than blue by the physics of scattering, humans are less sensitive to violet light and the Sun emits less violet relative to blue; our visual system and the Sun’s spectrum therefore shift the perceived scattered color toward blue (NOAA; UCAR) [3] [4].
7. Broader context and cultural uses of “sky blue”
“Sky blue” is also a named color in design and language—ranging across shades and cultural labels (Wikipedia; Figma color guide)—which shows that everyday usage conflates scientific explanation with aesthetic and linguistic conventions [9] [10].
8. Limits of available reporting and remaining complexities
Available sources explain the dominant mechanisms (molecular Rayleigh scattering, aerosols, and viewing geometry) but do not, in this set, delve into full radiative-transfer equations, quantitative spectral radiance curves, or how individual variations in human color perception map to measured sky spectra; for those technical details consult specialized atmospheric physics literature (sources provided here explain the phenomena qualitatively) [7] [11].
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
Why is the sky blue?

ANSWER SO FAR:
(none yet)

FACTS ALREADY VERIFIED:
(none yet)

PASSAGES:
[P1] (from Is the sky blue?)
Is the sky blue?
This article may be outdated. Consider refreshing it to get the most current information.
Executive summary
The sky appears blue to human observers because molecules in Earth’s atmosphere scatter short-wavelength (blue and violet) sunlight much more strongly than long wavelengths; our eyes and the Sun’s spectrum make the scattered light look blue (see NASA and UCAR explanations) [1] [2]. This color varies—near the horizon, with aerosols, at sunset, or on other planets—because scattering path length and particles change which wavelengths reach our eyes [3] [2] [1].
1. Why scientists say “the sky is blue”: Rayleigh scattering in plain language
Physicists attribute daytime sky color to Rayleigh scattering: sunlight is white but composed of many wavelengths, and air molecules (mostly nitrogen and oxygen) scatter shorter wavelengths—blue and violet—far more efficiently than red; since our eyes register blue more strongly and the Sun emits relatively less violet, the scattered light appears blue (NASA Space Place; UCAR Center for Science Education; NOAA) [1] [2] [3].

[P2] (from Sky Blue Color: Hex Code, Palettes & Meaning | Figma)
Sky blue symbolizes peace and serenity. With its soft blend of blue and white, this color conveys the serenity of a beautiful day. Sky blue is often considered an optimistic color, evoking clear skies and open seas.
In color psychology, sky blue inspires loyalty, trust, and innovation. It is also calming and soothing and can inspire feelings of relaxation and hopefulness.
In UI design, sky blue may be an effective background color to encourage focus and relaxation. You can also pair it with similar bright colors to inspire creativity. Creating contrast with sky blue can improve readability in a pleasant, refreshing palette.
The first recorded use of sky blue comes from 1681, referring to the color of a clear sky. While this was the first time the term appeared, the color of the sky has likely captivated human cultures for much longer.

[P3] (from Why Does the Sky Appear Blue?)
The blue sky reflects a fundamental harmony between celestial physics and human sensory biology. Molecular Rayleigh scattering paints our planetary canopy blue, providing a constant visual reminder of Earth's protective atmospheric envelope.

[P4] (from Why Does the Sky Appear Blue?)
Why Does the Sky Appear Blue?
The Short AnswerThe sky appears blue because molecules in Earth's atmosphere scatter short blue wavelengths of sunlight in all directions through Rayleigh scattering.
The sky appears blue because gas molecules in Earth's atmosphere scatter the shorter blue wavelengths of incoming sunlight in all directions far more efficiently than longer red wavelengths through a process known as Rayleigh scattering. This preferential dispersion distributes blue photons across the celestial sphere, illuminating the sky with its characteristic azure hue.
Sunlight traveling through space represents electromagnetic radiation composed of all visible colors mixed together, appearing nearly pure white to the human eye. Optics research conducted by NASA demonstrates that this white light spans a continuous spectrum ranging from long red wavelengths at seven hundred nanometers to short violet wavelengths near four hundred nanometers.

[P5] (from Is the sky blue?)
4. Aerosols, pollution and local factors that change sky color
Aerosols—sea salt, dust, volcanic ash or pollution—scatter and absorb light differently from tiny air molecules. More aerosols tend to mute or shift the blue toward paler tones, and can intensify reds at sunrise/sunset; regional and seasonal aerosol differences explain why sky color varies around the world (UCAR) [2].
5. Counterexamples: when the sky isn’t blue (and why)
The sky can be grey, white, orange, or reddish: clouds and large water droplets scatter all visible wavelengths similarly (giving white/grey clouds), and dense aerosols or smoke can tint the sky orange or brown. On Mars, because of its dust, daytime skies can be reddish or show a blue rim near the Sun at dusk—demonstrating the role of atmosphere composition and particle size in setting color (NASA; Royal Observatory) [1] [8].

[P6] (from Sky blue - Wikipedia)
[18] It is the colour of the sky with optimal visibility, when it is clear, perfectly or near-perfectly cloudless and sunny with an optimal quantity of humidity, absence or optimal quantity of atmospheric dust, aerosol/particulates with a good or at least moderate AIQ (Air Quality Index),[19][20] absence of mist, haze, resulting in a good diffusion of light blue without saturation, which causes the prevalence of the white or of the warm colours of sunrise and sunset; in these excellent conditions, it is possible to see Celeste and its variations[21][22][23][24] perpendicularly to the Sun, toward the horizon, where the sunlight is maximum as the sky is directly illuminated, and these shades merge with the golden light of solar rays and the white of the horizon, both in the morning and afternoon, or even across the entire region between the star and the horizon, when the star is high, relatively next to solar or true noon.

[P7] (from Why is the sky blue?)
It’s a common misconception that the sky is blue because it reflects the blue of the seas and oceans.
In fact, it’s the Earth's atmosphere, and a process known as 'scattering', that causes our skies to be blue.
Learn more with astronomers at the Royal Observatory Greenwich.
Why is the sky blue?
Here's the short answer...
As white light passes through our atmosphere, tiny air molecules cause it to ‘scatter’.
The scattering caused by these tiny air molecules (known as Rayleigh scattering) increases as the wavelength of light decreases.
Violet and blue light have the shortest wavelengths and red light has the longest.
Therefore, blue light is scattered more than red light and the sky appears blue during the day.

[P8] (from Is the sky blue?)
6. Perception matters: why “violet” isn’t the dominant color even if it’s scattered strongly
Although violet is scattered even more than blue by the physics of scattering, humans are less sensitive to violet light and the Sun emits less violet relative to blue; our visual system and the Sun’s spectrum therefore shift the perceived scattered color toward blue (NOAA; UCAR) [3] [4].
7. Broader context and cultural uses of “sky blue”
“Sky blue” is also a named color in design and language—ranging across shades and cultural labels (Wikipedia; Figma color guide)—which shows that everyday usage conflates scientific explanation with aesthetic and linguistic conventions [9] [10].
8. Limits of available reporting and remaining complexities
Available sources explain the dominant mechanisms (molecular Rayleigh scattering, aerosols, and viewing geometry) but do not, in this set, delve into full radiative-transfer equations, quantitative spectral radiance curves, or how individual variations in human color perception map to measured sky spectra; for those technical details consult specialized atmospheric physics literature (sources provided here explain the phenomena qualitatively) [7] [11].

````

## Errors and warnings

(none)

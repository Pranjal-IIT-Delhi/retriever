# fact-everest

**Question:** On the border of which two countries is Mount Everest?

Category: fact · as_of: - · mode rounds, budget standard
The system assumes you cache the prompt and schema where you host the model. Tokens: 1500 of question material; fixed apart, not in that count: system prompt 552 + schema 1782 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)).
Model requests stopped before sending: 1. Seconds: 30.9.

## Queries

1. On the border of which two countries is Mount Everest?
2. border two countries Mount Everest

## Search calls

| provider | query | outcome | results | seconds | error |
|---|---|---|---|---|---|
| tavily | On the border of which two countries is Mount Everest? | HTTPStatusError |  | 0.625 | Client error '432 ' for url 'https://api.tavily.com/search' For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432 |
| tavily | border two countries Mount Everest | HTTPStatusError |  | 0.641 | Client error '432 ' for url 'https://api.tavily.com/search' For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432 |
| exa | border two countries Mount Everest | results | 6 | 1.11 |  |
| exa | On the border of which two countries is Mount Everest? | results | 6 | 1.141 |  |
| jina | On the border of which two countries is Mount Everest? | results | 6 | 2.641 |  |
| jina | border two countries Mount Everest | results | 6 | 3.594 |  |
| wikipedia | On the border of which two countries is Mount Everest? | results | 6 | 12.5 |  |
| wikipedia | border two countries Mount Everest | results | 6 | 18.547 |  |

Retries after rate limits: 0.

## Pages picked

| rank | verdict | site | title | note | url |
|---|---|---|---|---|---|
| 1 | read | testbook.com | [Solved] Mount Everest lies on the border between which two countries |  | https://testbook.com/question-answer/mount-everest-lies-on-the-border-between-which-two--6882cc38b6c570f3ab89506c |
| 2 | read | en.wikipedia.org | Mount Everest |  | https://en.wikipedia.org/wiki/Mount_Everest |
| 3 | read | indexadventure.com | Where is Mount Everest Located? Muntele Everest |  | https://indexadventure.com/blog/where-is-mount-everest-located |
| 4 | not needed | reddit.com | Is the highest peak of mountain Everest equally split by the borders of Nepal ... | trying the Jina Reader | https://www.reddit.com/r/geography/comments/1ad5y5c/is_the_highest_peak_of_mountain_everest_equally/ |
| 5 | read | en.wikipedia.org | Everest: The Other Side |  | https://en.wikipedia.org/wiki/Everest%3A_The_Other_Side |
| 6 | blocked | reuters.com | Mount Everest is higher than we thought, say Nepal and China \| Reuters | HTTP 401 | https://www.reuters.com/world/china/mount-everest-is-higher-than-we-thought-say-nepal-china-2020-12-08/ |
| 7 | read | education.nationalgeographic.org | Mount Everest |  | https://education.nationalgeographic.org/resource/mount-everest/ |
| 8 | read | en.wikipedia.org | List of people who died climbing Mount Everest |  | https://en.wikipedia.org/wiki/List_of_people_who_died_climbing_Mount_Everest |
| 9 | blocked | kids.britannica.com | Mount Everest - Scholars \| Britannica Kids \| Encyclopedia | HTTP 403 | https://kids.britannica.com/scholars/article/Mount-Everest/33358 |

## Search results not picked

(none)

## Passages selected

Finding: error APIStatusError: Error code: 418 - round input dump: not sent to a model

### P1: Where is Mount Everest Located? Muntele Everest (121 words)

https://indexadventure.com/blog/where-is-mount-everest-located  

````text
Which Two Countries Share the Border of Mount Everest?
Nepal and China share the border of Mount Everest. The frontier runs straight across the summit, so the top of the mountain is the exact meeting point of the two nations. If you are asking which country shares mount everest border or which two countries share the border of mount everest, the pair is Nepal to the south and China (Tibet) to the north. No third country touches the peak.
Mount Everest is located on the international border between Nepal (in the south) and China (specifically the Tibet Autonomous Region in the north). The exact peak and the international boundary line run directly across the summit, meaning both countries share the mountain.
````

### P2: [Solved] Mount Everest lies on the border between which two countries (122 words)

https://testbook.com/question-answer/mount-everest-lies-on-the-border-between-which-two--6882cc38b6c570f3ab89506c  

````text
Question
Mount Everest lies on the border between which two countries?
This question was previously asked in
HP High Court Clerk Official Paper (Held On: 06 Jul, 2025)
            
Answer (Detailed Solution Below)
Option 2 : China and Nepal 
Free Tests
View all Free tests >
            HP High Court Clerk Mini Mock Test 2024 
                                 3.7 K Users
                                
                            50 Questions 
                            50 Marks 
                            60 Mins 
                        
Detailed Solution
The correct answer is China and Nepal.
 Key Points
- Mount Everest lies on the border between China (Tibet Autonomous Region) and Nepal, forming part of the Himalayan mountain range.
- It is the highest mountain in the world, with an official height of 8,848.86 meters (29,031.7 feet), as jointly declared by China and Nepal in December 2020.
````

### P3: Where is Mount Everest Located? Muntele Everest (130 words)

https://indexadventure.com/blog/where-is-mount-everest-located  

````text
Where is Mount Everest located? This is one of the most popular queries among trekkers and climbers around the world. Mount Everest, the highest peak on Earth, lies on the border between two Asian countries: Nepal and Tibet (China). It sits in the Mahalangur Himal sub-range of the Himalayas, above the Qing Zang Gaoyuan, the Tibetan Plateau. If you are looking for the exact location of Mount Everest, the summit rises directly on the Nepal-China border.
On the Nepali side, Mount Everest lies in the Solukhumbu district inside a protected area called Sagarmatha National Park. On the Tibetan side, Mount Everest lies in Tingri County in the Xigaze area. Because the international boundary runs across the summit, the southern slope belongs to Nepal and the northern slope belongs to China.
````

### P4: Where is Mount Everest Located? Muntele Everest (174 words)

https://indexadventure.com/blog/where-is-mount-everest-located  

````text
Mount Everest does not belong to a single country. It sits on the border between Nepal and the Tibet Autonomous Region of China. The international boundary crosses the summit, which means the southern side belongs to Nepal and the northern side belongs to China. So when people ask mount everest in which country, what country is mount everest in, or mount everest located in which country, the correct answer names both Nepal and China.
Mount Everest is located directly on the border between Nepal (in the Solukhumbu District) and Tibet (the Tibet Autonomous Region of China). Because the international boundary line runs straight across the summit, the world's highest peak is shared by both countries.
Nepal is home to Mount Everest along with seven other peaks among the ten highest on the planet, which is why it is often called the country of the Himalayas. For anyone searching mount everest which country, mount everest country, or mt everest country, the peak remains the crown of the Nepali Himalaya and the shared boundary with Tibet.
````

### P5: Mount Everest - Wikipedia (166 words)

https://en.wikipedia.org/wiki/Mount_Everest  

````text
Mount Everest



Mount Everest (known in Nepali as Sagarmāthā[a], in Sherpa as Chamolangma[4], and in Tibetan as Jomolangma/Čhomolangma[b]) is the highest mountain on Earth above sea level. It lies in the Mahalangur Himal sub-range of the Himalayas and marks part of the China–Nepal border at its summit.[5] Its height was most recently measured in 2020 through a joint survey by Nepalese and Chinese authorities as 8,848.86 m (29,031 ft 8+1⁄2 in).[6][7]
Mount Everest attracts many climbers, including highly experienced mountaineers. There are two main climbing routes, one approaching the summit from the southeast in Nepal (known as the standard route) and the other from the north in China. While not posing substantial technical climbing challenges on the standard route, Everest presents dangers such as altitude sickness, weather, and wind, as well as hazards from avalanches and the Khumbu Icefall. As of May 2024, 340 people have died on Everest. Over 200 bodies remain on the mountain and have not been removed due to the dangerous conditions.[8][9]
````

### P6: [Solved] Mount Everest lies on the border between which two countries (134 words)

https://testbook.com/question-answer/mount-everest-lies-on-the-border-between-which-two--6882cc38b6c570f3ab89506c  
Context: Key Points

````text
- The southern side of Mount Everest is located in Nepal, while the northern side lies in Tibet (China's autonomous region).
- In Nepal, Mount Everest is known as Sagarmatha, while in Tibet, it is called Chomolungma, highlighting its cultural significance to both regions.
- Mount Everest is part of the Mahalangur Himal sub-range of the Himalayas, which spans the Nepal-China border.
 Additional Information
- Historical Importance:
	
  - Mount Everest was first successfully climbed on May 29, 1953, by Sir Edmund Hillary of New Zealand and Tenzing Norgay, a Sherpa from Nepal.
  - The expedition was led by British mountaineer John Hunt.
- Formation of the Himalayan Range:
	
  - The Himalayas, including Mount Everest, were formed due to the collision of the Indian and Eurasian tectonic plates, which began around 50 million years ago.
````

### P7: Mount Everest - Wikipedia (114 words)

https://en.wikipedia.org/wiki/Mount_Everest  
Context: See also

````text
- The Himalayan Database – Elizabeth Hawley's climbing statistics
- Timeline of Mount Everest expeditions
Notes
- ↑ From Gokyo Ri
- ↑ Based on the 2020 surveys of elevation of snow cap, i.e. the highest point of permanent snow ice on the summit—as opposed to the highest point of rock, which was measured at roughly 8,844 metres. For more details, see Surveys.
- ↑ The position of the summit of Everest on the international border is clearly shown on detailed topographic mapping, including official Nepali mapping.
- ↑ It remains unclear whether George Mallory and Andrew Irvine reached the summit in 1924 or not. For more details, see 1924 British Mount Everest expedition.
````

### P8: List of people who died climbing Mount Everest - Wikipedia (46 words)

https://en.wikipedia.org/wiki/List_of_people_who_died_climbing_Mount_Everest  

````text
By nationality
[edit]
The table below indicates all the nationalities of the deaths on Mount Everest to date.
Some Mount Everest deaths had dual nationalities. The dual nationalities numbers are included in the table below and are marked by an asterisk (*) next to the country.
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
On the border of which two countries is Mount Everest?

ANSWER SO FAR:
(none yet)

FACTS ALREADY VERIFIED:
(none yet)

PASSAGES:
[P1] (from Where is Mount Everest Located? Muntele Everest)
Which Two Countries Share the Border of Mount Everest?
Nepal and China share the border of Mount Everest. The frontier runs straight across the summit, so the top of the mountain is the exact meeting point of the two nations. If you are asking which country shares mount everest border or which two countries share the border of mount everest, the pair is Nepal to the south and China (Tibet) to the north. No third country touches the peak.
Mount Everest is located on the international border between Nepal (in the south) and China (specifically the Tibet Autonomous Region in the north). The exact peak and the international boundary line run directly across the summit, meaning both countries share the mountain.

[P2] (from [Solved] Mount Everest lies on the border between which two countries)
Question
Mount Everest lies on the border between which two countries?
This question was previously asked in
HP High Court Clerk Official Paper (Held On: 06 Jul, 2025)
            
Answer (Detailed Solution Below)
Option 2 : China and Nepal 
Free Tests
View all Free tests >
            HP High Court Clerk Mini Mock Test 2024 
                                 3.7 K Users
                                
                            50 Questions 
                            50 Marks 
                            60 Mins 
                        
Detailed Solution
The correct answer is China and Nepal.
 Key Points
- Mount Everest lies on the border between China (Tibet Autonomous Region) and Nepal, forming part of the Himalayan mountain range.
- It is the highest mountain in the world, with an official height of 8,848.86 meters (29,031.7 feet), as jointly declared by China and Nepal in December 2020.

[P3] (from Where is Mount Everest Located? Muntele Everest)
Where is Mount Everest located? This is one of the most popular queries among trekkers and climbers around the world. Mount Everest, the highest peak on Earth, lies on the border between two Asian countries: Nepal and Tibet (China). It sits in the Mahalangur Himal sub-range of the Himalayas, above the Qing Zang Gaoyuan, the Tibetan Plateau. If you are looking for the exact location of Mount Everest, the summit rises directly on the Nepal-China border.
On the Nepali side, Mount Everest lies in the Solukhumbu district inside a protected area called Sagarmatha National Park. On the Tibetan side, Mount Everest lies in Tingri County in the Xigaze area. Because the international boundary runs across the summit, the southern slope belongs to Nepal and the northern slope belongs to China.

[P4] (from Where is Mount Everest Located? Muntele Everest)
Mount Everest does not belong to a single country. It sits on the border between Nepal and the Tibet Autonomous Region of China. The international boundary crosses the summit, which means the southern side belongs to Nepal and the northern side belongs to China. So when people ask mount everest in which country, what country is mount everest in, or mount everest located in which country, the correct answer names both Nepal and China.
Mount Everest is located directly on the border between Nepal (in the Solukhumbu District) and Tibet (the Tibet Autonomous Region of China). Because the international boundary line runs straight across the summit, the world's highest peak is shared by both countries.
Nepal is home to Mount Everest along with seven other peaks among the ten highest on the planet, which is why it is often called the country of the Himalayas. For anyone searching mount everest which country, mount everest country, or mt everest country, the peak remains the crown of the Nepali Himalaya and the shared boundary with Tibet.

[P5] (from Mount Everest - Wikipedia)
Mount Everest



Mount Everest (known in Nepali as Sagarmāthā[a], in Sherpa as Chamolangma[4], and in Tibetan as Jomolangma/Čhomolangma[b]) is the highest mountain on Earth above sea level. It lies in the Mahalangur Himal sub-range of the Himalayas and marks part of the China–Nepal border at its summit.[5] Its height was most recently measured in 2020 through a joint survey by Nepalese and Chinese authorities as 8,848.86 m (29,031 ft 8+1⁄2 in).[6][7]
Mount Everest attracts many climbers, including highly experienced mountaineers. There are two main climbing routes, one approaching the summit from the southeast in Nepal (known as the standard route) and the other from the north in China. While not posing substantial technical climbing challenges on the standard route, Everest presents dangers such as altitude sickness, weather, and wind, as well as hazards from avalanches and the Khumbu Icefall. As of May 2024, 340 people have died on Everest. Over 200 bodies remain on the mountain and have not been removed due to the dangerous conditions.[8][9]

[P6] (from [Solved] Mount Everest lies on the border between which two countries; Key Points)
- The southern side of Mount Everest is located in Nepal, while the northern side lies in Tibet (China's autonomous region).
- In Nepal, Mount Everest is known as Sagarmatha, while in Tibet, it is called Chomolungma, highlighting its cultural significance to both regions.
- Mount Everest is part of the Mahalangur Himal sub-range of the Himalayas, which spans the Nepal-China border.
 Additional Information
- Historical Importance:
	
  - Mount Everest was first successfully climbed on May 29, 1953, by Sir Edmund Hillary of New Zealand and Tenzing Norgay, a Sherpa from Nepal.
  - The expedition was led by British mountaineer John Hunt.
- Formation of the Himalayan Range:
	
  - The Himalayas, including Mount Everest, were formed due to the collision of the Indian and Eurasian tectonic plates, which began around 50 million years ago.

[P7] (from Mount Everest - Wikipedia; See also)
- The Himalayan Database – Elizabeth Hawley's climbing statistics
- Timeline of Mount Everest expeditions
Notes
- ↑ From Gokyo Ri
- ↑ Based on the 2020 surveys of elevation of snow cap, i.e. the highest point of permanent snow ice on the summit—as opposed to the highest point of rock, which was measured at roughly 8,844 metres. For more details, see Surveys.
- ↑ The position of the summit of Everest on the international border is clearly shown on detailed topographic mapping, including official Nepali mapping.
- ↑ It remains unclear whether George Mallory and Andrew Irvine reached the summit in 1924 or not. For more details, see 1924 British Mount Everest expedition.

[P8] (from List of people who died climbing Mount Everest - Wikipedia)
By nationality
[edit]
The table below indicates all the nationalities of the deaths on Mount Everest to date.
Some Mount Everest deaths had dual nationalities. The dual nationalities numbers are included in the table below and are marked by an asterisk (*) next to the country.

````

## Errors and warnings

- search tavily (On the border of which two countries is Mount Everest?): HTTPStatusError Client error '432 ' for url 'https://api.tavily.com/search'
For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432
- search tavily (border two countries Mount Everest): HTTPStatusError Client error '432 ' for url 'https://api.tavily.com/search'
For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432

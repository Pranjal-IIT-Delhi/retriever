# simpleqa-3793

**Question:** How many mountaineers were killed in the avalanche in Uttarkashi on 4 October 2022?

Category: simpleqa · as_of: - · mode rounds, budget standard
The system assumes you cache the prompt and schema where you host the model. Tokens: 2587 of question material; fixed apart, not in that count: system prompt 552 + schema 1782 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)).
Model requests stopped before sending: 1. Seconds: 8.2.

## Queries

1. How many mountaineers were killed in the avalanche in Uttarkashi on 4 October 2022?
2. many mountaineers killed avalanche Uttarkashi 4 October 2022

## Search calls

| provider | query | outcome | results | seconds | error |
|---|---|---|---|---|---|
| wikipedia | many mountaineers killed avalanche Uttarkashi 4 October 2022 | results | 3 | 0.875 |  |
| exa | How many mountaineers were killed in the avalanche in Uttarkashi on 4 October 2022? | results | 6 | 0.906 |  |
| exa | many mountaineers killed avalanche Uttarkashi 4 October 2022 | results | 6 | 1.219 |  |
| tavily | How many mountaineers were killed in the avalanche in Uttarkashi on 4 October 2022? | results | 6 | 1.375 |  |
| wikipedia | How many mountaineers were killed in the avalanche in Uttarkashi on 4 October 2022? | results | 3 | 1.39 |  |
| tavily | many mountaineers killed avalanche Uttarkashi 4 October 2022 | results | 6 | 1.906 |  |
| jina | many mountaineers killed avalanche Uttarkashi 4 October 2022 | results | 6 | 2.281 |  |
| jina | How many mountaineers were killed in the avalanche in Uttarkashi on 4 October 2022? | results | 6 | 3.812 |  |

Retries after rate limits: 0.

## Pages picked

| rank | verdict | site | title | note | url |
|---|---|---|---|---|---|
| 1 | read | en.wikipedia.org | 2022 Uttarakhand avalanche |  | https://en.wikipedia.org/wiki/2022_Uttarakhand_avalanche |
| 2 | read | etvbharat.com | Tribute On Draupadi's Danda II : Honouring The 2022 Uttarkashi Avalanche Victims |  | https://www.etvbharat.com/amp/en/!bharat/tribute-on-draupadis-danda-2-honouring-the-2022-uttarkashi-avalanche-victims-enn25100703774 |
| 3 | duplicate | etvbharat.com | Tribute On Draupadi's Danda II : Honouring The 2022 Uttarkashi Avalanche Victims | same page as https://www.etvbharat.com/amp/en/!bharat/tribute-on-draupadis-danda-2-honouring-the-2022-uttarkashi-avalanche-victims-enn25100703774 | https://www.etvbharat.com/en/!bharat/tribute-on-draupadis-danda-2-honouring-the-2022-uttarkashi-avalanche-victims-enn25100703774 |
| 4 | read | outdoorjournal.com | UPDATE: 27 Mountaineers on a Training Climb Killed by Massive ... |  | https://www.outdoorjournal.com/at-least-16-mountaineers-on-a-training-climb-killed-by-massive-avalanche-in-the-indian-himalaya/ |
| 5 | read | bbc.co.uk | Uttarakhand avalanche: At least 10 dead and dozens missing in Indian Himalayas - BBC News |  | https://www.bbc.co.uk/news/world-asia-india-63132996 |
| 6 | read | apnews.com | 10 mountaineers killed after avalanche in northern India \| AP News |  | https://apnews.com/article/sports-india-glaciers-avalanches-climate-and-environment-0801e721cfa7da75391854eeea0dc83f |
| 7 | blocked | telegraphindia.com | avalanche \| Uttarakhand: One more body of mountaineer retrieved from avalanche site, death toll rises to 27 - Telegraph India | HTTP 403 | https://www.telegraphindia.com/india/uttarakhand-one-more-body-of-mountaineer-retrieved-from-avalanche-site-death-toll-rises-to-27/cid/1890909 |
| 8 | read | en.wikipedia.org | Indo-Tibetan Border Police |  | https://en.wikipedia.org/wiki/Indo-Tibetan_Border_Police |

## Search results not picked

(none)

## Passages selected

Finding: error APIStatusError: Error code: 418 - round input dump: not sent to a model

### P1: Tribute On Draupadi's Danda II : Honouring The 2022 Uttarkashi Avalanche Victims (130 words)

https://www.etvbharat.com/amp/en/!bharat/tribute-on-draupadis-danda-2-honouring-the-2022-uttarkashi-avalanche-victims-enn25100703774  

````text
Uttarkashi:On October 4, 2022, twenty nine trainees and instructors from the Nehru Institute of Mountaineering Advanced Course were swept away by an avalanche while returning from a successful summit. All the 29 climbers were killed in the avalanche.
Tribute On Draupadi's Danda II : Honouring The 2022 Uttarkashi Avalanche Victims
NIM's resilient spirit: commemorating the 2022 avalanche tragedy and mountaineering feats

Published : October 7, 2025 at 5:37 PM IST
On the anniversary of the incident this year, Colonel Hemchandra Singh, Principal of the Jawahar Institute of Mountaineering and Allied Sports, and NIM's Captains Santosh Kumar, Vinod Gusain, Saurav Singh, Azad Rana, Anshul Galta, and six advanced course trainees successfully summited Draupadi's Danda-II peak.
The team dedicated the successful summit climb as a tribute to the martyred climbers of 2022.
````

### P2: 2022 Uttarakhand avalanche - Wikipedia (301 words)

https://en.wikipedia.org/wiki/2022_Uttarakhand_avalanche  

````text
2022 Uttarakhand avalanche
| 2022 Uttarakhand avalanche |  | 
|---|---|
|  |  | 
| Date | 4 October 2022 | 
|---|---|
| Location |  | 
| Deaths | 27 | 
On 4 October 2022, an avalanche at the Draupadi Ka Danda peak in Uttarakhand, India killed 27 mountaineers in the Advanced Mountaineering Course of the Nehru Institute of Mountaineering (NIM).[1] The death toll makes this the worst mountaineering disaster recorded in India.[2] 24 of the bodies were of trainee mountaineers and 2 were of their instructors.[3] As of 7 March 2024[update], one mountaineer is still missing.[4]
In 2022, the Indian subcontinent experienced a prolonged southwest monsoon season with above average precipitation. As a result, the snowfall accumulation in the Himalayas was significant during the standard autumn season for climbing.[5] This contributed to the slab avalanche that released a few hundred meters below the summit, sweeping the climbing party into a crevasse.[6]
Mountaineers at the Nehru Institute of Mountaineering announced that they will climb 11 previously unclimbed mountain peaks as a tribute to the victims of the avalanche.[4]
See also
[edit]
References
[edit]
- ↑ "Uttarakhand: One more body of mountaineer retrieved from avalanche site, death toll rises to 27". www.telegraphindia.com. Retrieved 2022-10-13.
- ↑ MASIH, ARCHANA. "India's Worst Mountaineering Tragedy". Rediff. Retrieved 2022-10-13.
- ↑ "Uttarakhand avalanche tragedy: 10 more bodies recovered, toll climbs to 26". The New Indian Express. Press Trust of India. 7 October 2022. Retrieved 31 January 2025.
- 1 2 "Uttarakhand: Unclimbed Peaks to Be Named After Mountaineers Died in Draupadi Ka Danda Avalanche". ETV Bharat. 7 March 2024. Retrieved 31 January 2025.
- ↑ "Statement on Climate of India during 2022". ReliefWeb. Government of India. Retrieved 7 August 2026.
- ↑ Griffin, Lindsay. "Uttarakhand Peak Access, Avalanche Disaster". The American Alpine Club. Retrieved 7 August 2026.
````

### P3: 10 mountaineers killed after avalanche in northern India (265 words)

https://apnews.com/article/sports-india-glaciers-avalanches-climate-and-environment-0801e721cfa7da75391854eeea0dc83f  

````text
10 mountaineers killed after avalanche in northern India
NEW DELHI (AP) — At least 10 trainee mountaineers died Tuesday after being swept away by an avalanche in the Himalayas in northern India, media reports said, as rescuers searched for 11 others missing.
A group of 29 people was hit by an avalanche on a mountain peak located in the Gangotri range of the Garhwal Himalayas on Tuesday morning, said Uttarakhand state police chief Ashok Kumar. He said rescuers pulled eight survivors from the snow and took them to a local hospital for treatment.
The Press Trust of India news agency reported 10 had died.
All the missing were undergoing training at a mountaineering institute but far from the avalanche site, Kumar said.
Uttarakhand state’s top elected official, Pushkar Singh Dhami, said the National Disaster Response Force and the Indian army deployed teams to help with rescue efforts. The Indian air force deployed two helicopters to search for the missing.
“It has happened for the first time in the history of Indian mountaineering that such a large group of trainee mountaineers has been killed in an avalanche,” said Amit Chowdhary, an official at the International Climbing and Mountaineering Federation and a former Indian air force officer.
Defense Minister Rajnath Singh said he was “deeply anguished” by the loss of lives in the avalanche.
“My condolences to the bereaved families who have lost their loved ones,” Singh tweeted.
Avalanches are common in the mountainous areas of Uttarakhand. Last year, a glacier burst in the state resulted in a flash flood that left more than 200 people dead.
````

### P4: UPDATE: 27 Mountaineers on a Training Climb Killed by Massive Avalanche in the Indian Himalaya (160 words)

https://www.outdoorjournal.com/at-least-16-mountaineers-on-a-training-climb-killed-by-massive-avalanche-in-the-indian-himalaya/  

````text
According to the latest bulletins, a total of 27 bodies have been recovered between 4th to 8th October. Of these, 16 were trainees, and two were instructors at NIM. Two students are still missing, while 13 have been rescued alive.

The inclement weather is hindering accessibility and rescue operations, as well as the comparative remoteness of the region. Of the two instructors who died, one was the 26-year-old Savita Kanswal, who had climbed Everest and Makalu over 16 days this year.
One of the rescued trainees defined the incident as horrific, and they had no time to react when the avalanche slab hit them, he said.
The region where the incident occurred is about 22 kilometres from the road-head with no network connectivity. The ITBP plans to set up a communication centre at the base camp. Trekking and mountaineering activities have been banned in Uttarkashi district for the next three days due to the meteorological department's rain and snow alert.
````

### P5: Uttarakhand avalanche: At least 10 dead and dozens missing in Indian Himalayas (360 words)

https://www.bbc.co.uk/news/world-asia-india-63132996  

````text
Uttarakhand avalanche: At least 10 dead and dozens missing in Indian Himalayas
- Published

The disaster happened high in mountains in Uttarakhand state
At least 10 people have been killed and many more are missing after an avalanche struck a team of mountaineers high in the Indian Himalayas.
The 34 trainees and seven instructors were practising navigation when they were hit on their descent from a peak in the northern state of Uttarakhand.
Police say 14 people have been rescued, while nearly 20 are still missing.
Earlier reports said the party had been swept into a crevasse. India's air force is helping with rescue efforts.
The group was made up of trainees from the nearby Nehru Institute of Mountaineering. It said they had been returning from Mount Draupadi Danda-2 (5,670m; 18,602 feet), external when the avalanche struck.
Authorities were alerted at around 09:30 local time (04:00 GMT) on Tuesday, rescue workers said.
Search efforts were paused overnight because of rain and snowfall but resumed on Wednesday.
Uttarakhand police chief Ashok Kumar told ANI news agency that rescue teams could restart operations as the weather had cleared up. "Today six bodies have been recovered. And till now a total of 10 bodies have been recovered," he said.
Earlier, Mr Kumar had told Reuters news agency that the Indian Air Force was doing an aerial recce of the mountain as "it wasn't easy to reach the spot" where the accident happened.
Defence Minister Rajnath Singh wrote on Twitter: "Deeply anguished by the loss of precious lives due to landslide which has struck the mountaineering expedition carried out by the Nehru Mountaineering Institute in Uttarkashi."
It comes a week after the body of famed US ski mountaineer Hilaree Nelson was found in the Nepali Himalayas.
Ms Nelson, regarded as one of the greatest mountaineers of her generation, was reported to have fallen into a deep crevasse after reaching the summit of Mount Manaslu.
On the same day she went missing, one person was killed and more than a dozen injured in an avalanche lower down on the same peak.
Related topics
  - Published7 February 2021

  - Published28 September 2022

  - Published24 September 2022
````

### P6: UPDATE: 27 Mountaineers on a Training Climb Killed by Massive Avalanche in the Indian Himalaya (124 words)

https://www.outdoorjournal.com/at-least-16-mountaineers-on-a-training-climb-killed-by-massive-avalanche-in-the-indian-himalaya/  

````text
Note: This is a developing news story with reporting by journalist Yogesh Kumar in India, and will be updated with the latest information available. Main image credit Central Command, Indian Army (via Twitter). Updated October 9, 2022.
A group of student mountaineers and instructors from India's famed Nehru Institute of Mountaineering (NIM) were hit by an avalanche on Oct 4 at 08:45 am when descending from the summit of Draupadi ka Danda 2 (5,670 meters), a peak in the Gangotri range of the Garhwal Himalayas in Uttarakhand, India.
Based on official reports, there were 34 students, 7 instructors, and 1 medical assistant on the peak at the time. Some survivors made it back to camp while most were trapped up high on the glacier.
````

### P7: Tribute On Draupadi's Danda II : Honouring The 2022 Uttarkashi Avalanche Victims (154 words)

https://www.etvbharat.com/amp/en/!bharat/tribute-on-draupadis-danda-2-honouring-the-2022-uttarkashi-avalanche-victims-enn25100703774  

````text
Trainees, instructors, and officials from the Nehru Institute of Mountaineering (NIM) Mixed Advanced Course paid tribute to the climbers who died in the avalanche accident during the Draupadi Ka Danda II summit by successfully summiting the peak three years later.
Every year, NIM concludes the Advanced Course after the Basic Course with the ascent of Draupadi Ka Danda II, located at an altitude of approximately 5,670 meters above sea level.
According to information received from NIM, the institute commenced an advanced mountaineering course on September 11, which will conclude in October. During this course, trainees were taught the intricacies of mountaineering in the high Himalayan regions and were also given information on living in the surrounding environment.
India had lost Everest conquerors Savita and Naumi in the 2022 accident. Savita Kanswal was a trainer on that expedition. Savita had made a name for herself in the field of mountaineering in a very short time.
````

### P8: Tribute On Draupadi's Danda II : Honouring The 2022 Uttarkashi Avalanche Victims (132 words)

https://www.etvbharat.com/amp/en/!bharat/tribute-on-draupadis-danda-2-honouring-the-2022-uttarkashi-avalanche-victims-enn25100703774  

````text
In May 2022, Savita set a national record by successfully climbing Mount Everest and Mount Makalu within 15 days. Last year, Savita was posthumously awarded the Tenzing Norgay National Adventure Award for her outstanding achievements in mountaineering, which was received by her father, Radheshyam Kanswal.
Naomi Rawat, from Bhukki village in the Bhatwadi block, was also a victim of the accident. She was a budding mountaineer who had joined NIM as a trainer.
To pay tribute to the 11 Uttarakhand climbers who died in the 2022 avalanche, NIM successfully climbed 11 unclimbed peaks located in Mana, Chamoli, in the Garhwal Himalayas last year.
Seven of these peaks were over 6,000 meters in height and four were up to 6,000 meters in height. Proposals were submitted to name them after the deceased climbers.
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
How many mountaineers were killed in the avalanche in Uttarkashi on 4 October 2022?

ANSWER SO FAR:
(none yet)

FACTS ALREADY VERIFIED:
(none yet)

PASSAGES:
[P1] (from Tribute On Draupadi's Danda II : Honouring The 2022 Uttarkashi Avalanche Victims)
Uttarkashi:On October 4, 2022, twenty nine trainees and instructors from the Nehru Institute of Mountaineering Advanced Course were swept away by an avalanche while returning from a successful summit. All the 29 climbers were killed in the avalanche.
Tribute On Draupadi's Danda II : Honouring The 2022 Uttarkashi Avalanche Victims
NIM's resilient spirit: commemorating the 2022 avalanche tragedy and mountaineering feats

Published : October 7, 2025 at 5:37 PM IST
On the anniversary of the incident this year, Colonel Hemchandra Singh, Principal of the Jawahar Institute of Mountaineering and Allied Sports, and NIM's Captains Santosh Kumar, Vinod Gusain, Saurav Singh, Azad Rana, Anshul Galta, and six advanced course trainees successfully summited Draupadi's Danda-II peak.
The team dedicated the successful summit climb as a tribute to the martyred climbers of 2022.

[P2] (from 2022 Uttarakhand avalanche - Wikipedia)
2022 Uttarakhand avalanche
| 2022 Uttarakhand avalanche |  | 
|---|---|
|  |  | 
| Date | 4 October 2022 | 
|---|---|
| Location |  | 
| Deaths | 27 | 
On 4 October 2022, an avalanche at the Draupadi Ka Danda peak in Uttarakhand, India killed 27 mountaineers in the Advanced Mountaineering Course of the Nehru Institute of Mountaineering (NIM).[1] The death toll makes this the worst mountaineering disaster recorded in India.[2] 24 of the bodies were of trainee mountaineers and 2 were of their instructors.[3] As of 7 March 2024[update], one mountaineer is still missing.[4]
In 2022, the Indian subcontinent experienced a prolonged southwest monsoon season with above average precipitation. As a result, the snowfall accumulation in the Himalayas was significant during the standard autumn season for climbing.[5] This contributed to the slab avalanche that released a few hundred meters below the summit, sweeping the climbing party into a crevasse.[6]
Mountaineers at the Nehru Institute of Mountaineering announced that they will climb 11 previously unclimbed mountain peaks as a tribute to the victims of the avalanche.[4]
See also
[edit]
References
[edit]
- ↑ "Uttarakhand: One more body of mountaineer retrieved from avalanche site, death toll rises to 27". www.telegraphindia.com. Retrieved 2022-10-13.
- ↑ MASIH, ARCHANA. "India's Worst Mountaineering Tragedy". Rediff. Retrieved 2022-10-13.
- ↑ "Uttarakhand avalanche tragedy: 10 more bodies recovered, toll climbs to 26". The New Indian Express. Press Trust of India. 7 October 2022. Retrieved 31 January 2025.
- 1 2 "Uttarakhand: Unclimbed Peaks to Be Named After Mountaineers Died in Draupadi Ka Danda Avalanche". ETV Bharat. 7 March 2024. Retrieved 31 January 2025.
- ↑ "Statement on Climate of India during 2022". ReliefWeb. Government of India. Retrieved 7 August 2026.
- ↑ Griffin, Lindsay. "Uttarakhand Peak Access, Avalanche Disaster". The American Alpine Club. Retrieved 7 August 2026.

[P3] (from 10 mountaineers killed after avalanche in northern India)
10 mountaineers killed after avalanche in northern India
NEW DELHI (AP) — At least 10 trainee mountaineers died Tuesday after being swept away by an avalanche in the Himalayas in northern India, media reports said, as rescuers searched for 11 others missing.
A group of 29 people was hit by an avalanche on a mountain peak located in the Gangotri range of the Garhwal Himalayas on Tuesday morning, said Uttarakhand state police chief Ashok Kumar. He said rescuers pulled eight survivors from the snow and took them to a local hospital for treatment.
The Press Trust of India news agency reported 10 had died.
All the missing were undergoing training at a mountaineering institute but far from the avalanche site, Kumar said.
Uttarakhand state’s top elected official, Pushkar Singh Dhami, said the National Disaster Response Force and the Indian army deployed teams to help with rescue efforts. The Indian air force deployed two helicopters to search for the missing.
“It has happened for the first time in the history of Indian mountaineering that such a large group of trainee mountaineers has been killed in an avalanche,” said Amit Chowdhary, an official at the International Climbing and Mountaineering Federation and a former Indian air force officer.
Defense Minister Rajnath Singh said he was “deeply anguished” by the loss of lives in the avalanche.
“My condolences to the bereaved families who have lost their loved ones,” Singh tweeted.
Avalanches are common in the mountainous areas of Uttarakhand. Last year, a glacier burst in the state resulted in a flash flood that left more than 200 people dead.

[P4] (from UPDATE: 27 Mountaineers on a Training Climb Killed by Massive Avalanche in the Indian Himalaya)
According to the latest bulletins, a total of 27 bodies have been recovered between 4th to 8th October. Of these, 16 were trainees, and two were instructors at NIM. Two students are still missing, while 13 have been rescued alive.

The inclement weather is hindering accessibility and rescue operations, as well as the comparative remoteness of the region. Of the two instructors who died, one was the 26-year-old Savita Kanswal, who had climbed Everest and Makalu over 16 days this year.
One of the rescued trainees defined the incident as horrific, and they had no time to react when the avalanche slab hit them, he said.
The region where the incident occurred is about 22 kilometres from the road-head with no network connectivity. The ITBP plans to set up a communication centre at the base camp. Trekking and mountaineering activities have been banned in Uttarkashi district for the next three days due to the meteorological department's rain and snow alert.

[P5] (from Uttarakhand avalanche: At least 10 dead and dozens missing in Indian Himalayas)
Uttarakhand avalanche: At least 10 dead and dozens missing in Indian Himalayas
- Published

The disaster happened high in mountains in Uttarakhand state
At least 10 people have been killed and many more are missing after an avalanche struck a team of mountaineers high in the Indian Himalayas.
The 34 trainees and seven instructors were practising navigation when they were hit on their descent from a peak in the northern state of Uttarakhand.
Police say 14 people have been rescued, while nearly 20 are still missing.
Earlier reports said the party had been swept into a crevasse. India's air force is helping with rescue efforts.
The group was made up of trainees from the nearby Nehru Institute of Mountaineering. It said they had been returning from Mount Draupadi Danda-2 (5,670m; 18,602 feet), external when the avalanche struck.
Authorities were alerted at around 09:30 local time (04:00 GMT) on Tuesday, rescue workers said.
Search efforts were paused overnight because of rain and snowfall but resumed on Wednesday.
Uttarakhand police chief Ashok Kumar told ANI news agency that rescue teams could restart operations as the weather had cleared up. "Today six bodies have been recovered. And till now a total of 10 bodies have been recovered," he said.
Earlier, Mr Kumar had told Reuters news agency that the Indian Air Force was doing an aerial recce of the mountain as "it wasn't easy to reach the spot" where the accident happened.
Defence Minister Rajnath Singh wrote on Twitter: "Deeply anguished by the loss of precious lives due to landslide which has struck the mountaineering expedition carried out by the Nehru Mountaineering Institute in Uttarkashi."
It comes a week after the body of famed US ski mountaineer Hilaree Nelson was found in the Nepali Himalayas.
Ms Nelson, regarded as one of the greatest mountaineers of her generation, was reported to have fallen into a deep crevasse after reaching the summit of Mount Manaslu.
On the same day she went missing, one person was killed and more than a dozen injured in an avalanche lower down on the same peak.
Related topics
  - Published7 February 2021

  - Published28 September 2022

  - Published24 September 2022

[P6] (from UPDATE: 27 Mountaineers on a Training Climb Killed by Massive Avalanche in the Indian Himalaya)
Note: This is a developing news story with reporting by journalist Yogesh Kumar in India, and will be updated with the latest information available. Main image credit Central Command, Indian Army (via Twitter). Updated October 9, 2022.
A group of student mountaineers and instructors from India's famed Nehru Institute of Mountaineering (NIM) were hit by an avalanche on Oct 4 at 08:45 am when descending from the summit of Draupadi ka Danda 2 (5,670 meters), a peak in the Gangotri range of the Garhwal Himalayas in Uttarakhand, India.
Based on official reports, there were 34 students, 7 instructors, and 1 medical assistant on the peak at the time. Some survivors made it back to camp while most were trapped up high on the glacier.

[P7] (from Tribute On Draupadi's Danda II : Honouring The 2022 Uttarkashi Avalanche Victims)
Trainees, instructors, and officials from the Nehru Institute of Mountaineering (NIM) Mixed Advanced Course paid tribute to the climbers who died in the avalanche accident during the Draupadi Ka Danda II summit by successfully summiting the peak three years later.
Every year, NIM concludes the Advanced Course after the Basic Course with the ascent of Draupadi Ka Danda II, located at an altitude of approximately 5,670 meters above sea level.
According to information received from NIM, the institute commenced an advanced mountaineering course on September 11, which will conclude in October. During this course, trainees were taught the intricacies of mountaineering in the high Himalayan regions and were also given information on living in the surrounding environment.
India had lost Everest conquerors Savita and Naumi in the 2022 accident. Savita Kanswal was a trainer on that expedition. Savita had made a name for herself in the field of mountaineering in a very short time.

[P8] (from Tribute On Draupadi's Danda II : Honouring The 2022 Uttarkashi Avalanche Victims)
In May 2022, Savita set a national record by successfully climbing Mount Everest and Mount Makalu within 15 days. Last year, Savita was posthumously awarded the Tenzing Norgay National Adventure Award for her outstanding achievements in mountaineering, which was received by her father, Radheshyam Kanswal.
Naomi Rawat, from Bhukki village in the Bhatwadi block, was also a victim of the accident. She was a budding mountaineer who had joined NIM as a trainer.
To pay tribute to the 11 Uttarakhand climbers who died in the 2022 avalanche, NIM successfully climbed 11 unclimbed peaks located in Mana, Chamoli, in the Garhwal Himalayas last year.
Seven of these peaks were over 6,000 meters in height and four were up to 6,000 meters in height. Proposals were submitted to name them after the deceased climbers.

````

## Errors and warnings

(none)

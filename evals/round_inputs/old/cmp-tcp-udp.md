# cmp-tcp-udp

**Question:** Compare TCP and UDP for real-time video calls.

Category: compare · as_of: - · mode rounds, budget standard
The system assumes you cache the prompt and schema where you host the model. Tokens: 1374 of question material; fixed apart, not in that count: system prompt 552 + schema 1782 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)).
Model requests stopped before sending: 1. Seconds: 17.8.

## Queries

1. Compare TCP and UDP for real-time video calls.
2. Compare TCP UDP real-time video calls

## Search calls

| provider | query | outcome | results | seconds | error |
|---|---|---|---|---|---|
| wikipedia | Compare TCP and UDP for real-time video calls. | results | 6 | 0.843 |  |
| exa | Compare TCP UDP real-time video calls | results | 6 | 1.218 |  |
| wikipedia | Compare TCP UDP real-time video calls | results | 6 | 1.359 |  |
| tavily | Compare TCP and UDP for real-time video calls. | results | 6 | 1.468 |  |
| exa | Compare TCP and UDP for real-time video calls. | results | 6 | 1.625 |  |
| tavily | Compare TCP UDP real-time video calls | results | 6 | 1.718 |  |
| jina | Compare TCP and UDP for real-time video calls. | results | 6 | 2.343 |  |
| jina | Compare TCP UDP real-time video calls | results | 6 | 4.109 |  |

Retries after rate limits: 0.

## Pages picked

| rank | verdict | site | title | note | url |
|---|---|---|---|---|---|
| 1 | read | linkedin.com | How TCP and UDP work in WebRTC for video calls \| Sathish R posted on the topic \| LinkedIn |  | https://www.linkedin.com/posts/sathish-r-sh_webrtcpeer-to-peer-connection-analysis-activity-7393724158771159040-Zf-n |
| 2 | read | antmedia.io | TCP vs UDP: What's the Difference for Video Streaming? |  | https://antmedia.io/tcp-vs-udp-video-streaming/ |
| 3 | not needed | reddit.com | Understanding TCP, UDP and videoconferencing protocols | trying the Jina Reader | https://www.reddit.com/r/networking/comments/a8so2p/understanding_tcp_udp_and_videoconferencing/ |
| 4 | read | forasoft.com | TCP or UDP for Video Streaming? Which Protocol and Why |  | https://www.forasoft.com/learn/video-streaming/articles-streaming/tcp-vs-udp-for-streaming |
| 5 | read | blog.webex.com | RTP Transmission: coping with real networks |  | https://blog.webex.com/engineering/rtp-transmission-coping-with-real-networks/ |
| 6 | short | reddit.com | Streaming UDP or TCP? : r/networking | too short (0 characters) | https://www.reddit.com/r/networking/comments/v35i40/streaming_udp_or_tcp/ |
| 7 | read | en.wikipedia.org | Transmission Control Protocol |  | https://en.wikipedia.org/wiki/Transmission_Control_Protocol |
| 8 | read | hpbn.co | Browser APIs and Protocols: WebRTC - High Performance Browser Networking (O'Reilly) |  | https://hpbn.co/webrtc/ |
| 9 | read | cloudflare.com | How WebRTC works: What is WebRTC used for? |  | https://www.cloudflare.com/learning/video-streaming/how-webrtc-works/ |

## Search results not picked

(none)

## Passages selected

Finding: error APIStatusError: Error code: 418 - round input dump: not sent to a model

### P1: RTP Transmission: coping with real networks (122 words)

https://blog.webex.com/engineering/rtp-transmission-coping-with-real-networks/  

````text
UDP over TCP
When comparing TCP to UDP in the chart above, we see that UDP is a much simpler protocol, with none of the feedback and acknowledgement that makes TCP reliable and ordered. This means that media sent over UDP will generally have a significantly lower latency than TCP, so in cases where latency in important UDP is used in preference to TCP, even though doing so introduces significant complexity, coping with the lossy, out-of-order nature of UDP (see the Resilience section when it becomes available). TCP may still be used as a fallback if UDP is unavailable and may be used preferentially in cases where latency requirements are less stringent, such as unidirectional streaming over platforms such as Facebook Live.
````

### P2: How TCP and UDP work in WebRTC for video calls \| Sathish R posted on the topic \| LinkedIn (136 words)

https://www.linkedin.com/posts/sathish-r-sh_webrtcpeer-to-peer-connection-analysis-activity-7393724158771159040-Zf-n  

````text
Ever wondered how your video call connects so fast while your file download takes ages? It’s all about TCP vs UDP — and WebRTC makes it even cooler. TCP → Handshake → Mutual connection and acknowledgment of all data. UDP → “Yo bro, I’m sending you something — that’s close enough.” TCP focuses on reliability — every packet must be acknowledged. UDP focuses on speed — even if a few packets drop, it keeps going. Perfect for real-time communication like video or voice calls. WebRTC (Web Real-Time Communication) enables browsers to share audio, video, and data directly using a peer-to-peer (P2P) model. Instead of routing everything through a central server, your browser talks directly to another browser. Next time your video call connects instantly, thank UDP for being chill — and WebRTC for making it smart.
````

### P3: How TCP and UDP work in WebRTC for video calls \| Sathish R posted on the topic \| LinkedIn (122 words)

https://www.linkedin.com/posts/sathish-r-sh_webrtcpeer-to-peer-connection-analysis-activity-7393724158771159040-Zf-n  

````text
How TCP and UDP work in WebRTC for video calls
More Relevant Posts
- Both developing the application and system design are important, but system design matters more. Have you ever wondered about the infrastructure behind media-sharing platforms like Zoom, Google Meet, and WhatsApp video calls? How do millions of users connect simultaneously to attend webinars, communicate with each other, and support various real-time scenarios? Networking plays a vital role in making this possible. There are a few topologies that help in these scenarios. Mesh — 1 to 2 peers = small friends project. SFU — 3 to 10 peers = Group Meeting and Calls MCU — 50+ peers / broadcasting = Webinar, Launch Event Check out the blog for simpler explanations!
````

### P4: TCP or UDP for Video Streaming? Which Protocol and Why (168 words)

https://www.forasoft.com/learn/video-streaming/articles-streaming/tcp-vs-udp-for-streaming  

````text
The right question is not "TCP or UDP, which is more reliable?" but "what does my application define as 'arrived in time'?" For a 24-second OTT buffer, TCP's eventual delivery is in time. For a 100-ms conferencing budget, anything that does not arrive within 100 ms is gone — and TCP's retransmission cannot meet that budget, so its "reliability" is moot.
Treat reliability as a budget, not a property. UDP plus your own loss-recovery is more reliable inside a tight latency budget than TCP. TCP is more reliable outside any budget. Pick the one that matches your budget.
TCP vs UDP for video streaming: FAQ
Does video streaming use TCP or UDP?
Both. On-demand and large-audience live streaming (HLS and MPEG-DASH, the way most VOD services deliver) runs over TCP, or over QUIC on UDP where HTTP/3 is available, because a few seconds of buffer hide retransmissions. Real-time video (video calls, WebRTC, SRT contribution, surveillance live view) runs over UDP because it cannot wait for a lost packet.
````

### P5: TCP or UDP for Video Streaming? Which Protocol and Why (67 words)

https://www.forasoft.com/learn/video-streaming/articles-streaming/tcp-vs-udp-for-streaming  

````text
This is why every real-time streaming protocol sits on UDP. The protocol's job is to make UDP less bad — to add the right kind of loss recovery, the kind that does not block the head of the line.
TCP versus UDP — the comparison table you can hand to your team
Six dimensions, two columns. Memorise the table; almost every streaming protocol-choice debate fits inside it.
````

### P6: TCP vs UDP: What's the Difference for Video Streaming? (122 words)

https://antmedia.io/tcp-vs-udp-video-streaming/  

````text
The choice between TCP and UDP depends on your specific streaming requirements. TCP’s reliability makes it ideal for video-on-demand services where buffering is acceptable. UDP’s speed advantage shines in live streaming and real-time communication where instant delivery matters more than perfect accuracy.
What Modern Protocols Build on TCP and UDP?
Several specialized streaming protocols build upon TCP and UDP foundations to optimize video delivery for specific use cases. The eight protocols that dominate professional streaming in 2026 — WebRTC, HLS, LL-HLS, RTMP, MPEG-DASH, CMAF, RTSP, and SRT — each inherit specific characteristics from their TCP or UDP transport base, which is why understanding the transport layer determines how you architect the full video streaming protocol stack for your platform.
What is WebRTC?
````

### P7: TCP vs UDP: What's the Difference for Video Streaming? (149 words)

https://antmedia.io/tcp-vs-udp-video-streaming/  

````text
Web Real-Time Communication (WebRTC) uses UDP as its transport layer, enabling browser-based video calls and live streaming with less than 500-1000 milliseconds of latency. WebRTC includes mechanisms to handle packet loss through Forward Error Correction (FEC) and selective retransmissions, addressing UDP’s reliability concerns.
Ant Media Server leverages WebRTC to deliver ultra-low latency streaming for applications requiring real-time interaction. Video conferencing, live auctions, and interactive broadcasts benefit from WebRTC’s speed while maintaining acceptable quality through adaptive bitrate streaming.
What is SRT?
Secure Reliable Transport (SRT) operates over UDP but adds reliability features typically associated with TCP. SRT implements automatic repeat request (ARQ) mechanisms to retransmit lost packets without the delays caused by TCP’s congestion control.
The protocol excels at streaming over unpredictable networks like cellular connections or congested internet links. By adjusting retransmission buffers based on network conditions, SRT maintains stream quality even when packet loss rates climb above 10%.
````

### P8: RTP Transmission: coping with real networks (59 words)

https://blog.webex.com/engineering/rtp-transmission-coping-with-real-networks/  

````text
In the previous blog we introduced the RTP format. In this blog, we will cover how RTP packets are sent across networks in the real world, and some of the challenges that can follow.
RTP Transmission
While most internet traffic is TCP-based, real-time media is generally sent over UDP instead. There are some key differences between TCP and UDP:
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
Compare TCP and UDP for real-time video calls.

ANSWER SO FAR:
(none yet)

FACTS ALREADY VERIFIED:
(none yet)

PASSAGES:
[P1] (from RTP Transmission: coping with real networks)
UDP over TCP
When comparing TCP to UDP in the chart above, we see that UDP is a much simpler protocol, with none of the feedback and acknowledgement that makes TCP reliable and ordered. This means that media sent over UDP will generally have a significantly lower latency than TCP, so in cases where latency in important UDP is used in preference to TCP, even though doing so introduces significant complexity, coping with the lossy, out-of-order nature of UDP (see the Resilience section when it becomes available). TCP may still be used as a fallback if UDP is unavailable and may be used preferentially in cases where latency requirements are less stringent, such as unidirectional streaming over platforms such as Facebook Live.

[P2] (from How TCP and UDP work in WebRTC for video calls | Sathish R posted on the topic | LinkedIn)
Ever wondered how your video call connects so fast while your file download takes ages? It’s all about TCP vs UDP — and WebRTC makes it even cooler. TCP → Handshake → Mutual connection and acknowledgment of all data. UDP → “Yo bro, I’m sending you something — that’s close enough.” TCP focuses on reliability — every packet must be acknowledged. UDP focuses on speed — even if a few packets drop, it keeps going. Perfect for real-time communication like video or voice calls. WebRTC (Web Real-Time Communication) enables browsers to share audio, video, and data directly using a peer-to-peer (P2P) model. Instead of routing everything through a central server, your browser talks directly to another browser. Next time your video call connects instantly, thank UDP for being chill — and WebRTC for making it smart.

[P3] (from How TCP and UDP work in WebRTC for video calls | Sathish R posted on the topic | LinkedIn)
How TCP and UDP work in WebRTC for video calls
More Relevant Posts
- Both developing the application and system design are important, but system design matters more. Have you ever wondered about the infrastructure behind media-sharing platforms like Zoom, Google Meet, and WhatsApp video calls? How do millions of users connect simultaneously to attend webinars, communicate with each other, and support various real-time scenarios? Networking plays a vital role in making this possible. There are a few topologies that help in these scenarios. Mesh — 1 to 2 peers = small friends project. SFU — 3 to 10 peers = Group Meeting and Calls MCU — 50+ peers / broadcasting = Webinar, Launch Event Check out the blog for simpler explanations!

[P4] (from TCP or UDP for Video Streaming? Which Protocol and Why)
The right question is not "TCP or UDP, which is more reliable?" but "what does my application define as 'arrived in time'?" For a 24-second OTT buffer, TCP's eventual delivery is in time. For a 100-ms conferencing budget, anything that does not arrive within 100 ms is gone — and TCP's retransmission cannot meet that budget, so its "reliability" is moot.
Treat reliability as a budget, not a property. UDP plus your own loss-recovery is more reliable inside a tight latency budget than TCP. TCP is more reliable outside any budget. Pick the one that matches your budget.
TCP vs UDP for video streaming: FAQ
Does video streaming use TCP or UDP?
Both. On-demand and large-audience live streaming (HLS and MPEG-DASH, the way most VOD services deliver) runs over TCP, or over QUIC on UDP where HTTP/3 is available, because a few seconds of buffer hide retransmissions. Real-time video (video calls, WebRTC, SRT contribution, surveillance live view) runs over UDP because it cannot wait for a lost packet.

[P5] (from TCP or UDP for Video Streaming? Which Protocol and Why)
This is why every real-time streaming protocol sits on UDP. The protocol's job is to make UDP less bad — to add the right kind of loss recovery, the kind that does not block the head of the line.
TCP versus UDP — the comparison table you can hand to your team
Six dimensions, two columns. Memorise the table; almost every streaming protocol-choice debate fits inside it.

[P6] (from TCP vs UDP: What's the Difference for Video Streaming?)
The choice between TCP and UDP depends on your specific streaming requirements. TCP’s reliability makes it ideal for video-on-demand services where buffering is acceptable. UDP’s speed advantage shines in live streaming and real-time communication where instant delivery matters more than perfect accuracy.
What Modern Protocols Build on TCP and UDP?
Several specialized streaming protocols build upon TCP and UDP foundations to optimize video delivery for specific use cases. The eight protocols that dominate professional streaming in 2026 — WebRTC, HLS, LL-HLS, RTMP, MPEG-DASH, CMAF, RTSP, and SRT — each inherit specific characteristics from their TCP or UDP transport base, which is why understanding the transport layer determines how you architect the full video streaming protocol stack for your platform.
What is WebRTC?

[P7] (from TCP vs UDP: What's the Difference for Video Streaming?)
Web Real-Time Communication (WebRTC) uses UDP as its transport layer, enabling browser-based video calls and live streaming with less than 500-1000 milliseconds of latency. WebRTC includes mechanisms to handle packet loss through Forward Error Correction (FEC) and selective retransmissions, addressing UDP’s reliability concerns.
Ant Media Server leverages WebRTC to deliver ultra-low latency streaming for applications requiring real-time interaction. Video conferencing, live auctions, and interactive broadcasts benefit from WebRTC’s speed while maintaining acceptable quality through adaptive bitrate streaming.
What is SRT?
Secure Reliable Transport (SRT) operates over UDP but adds reliability features typically associated with TCP. SRT implements automatic repeat request (ARQ) mechanisms to retransmit lost packets without the delays caused by TCP’s congestion control.
The protocol excels at streaming over unpredictable networks like cellular connections or congested internet links. By adjusting retransmission buffers based on network conditions, SRT maintains stream quality even when packet loss rates climb above 10%.

[P8] (from RTP Transmission: coping with real networks)
In the previous blog we introduced the RTP format. In this blog, we will cover how RTP packets are sent across networks in the real world, and some of the challenges that can follow.
RTP Transmission
While most internet traffic is TCP-based, real-time media is generally sent over UDP instead. There are some key differences between TCP and UDP:

````

## Errors and warnings

(none)

# cmp-tcp-udp

**Question:** Compare TCP and UDP for real-time video calls.

Category: compare · as_of: - · mode rounds, budget standard
The system assumes you cache the prompt and schema where you host the model. Tokens: 1455 of question material; fixed apart, not in that count: system prompt 552 + schema 1782 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)).
Model requests stopped before sending: 1. Seconds: 30.6.

## Queries

1. Compare TCP and UDP for real-time video calls.
2. Compare TCP UDP real-time video calls

## Search calls

| provider | query | outcome | results | seconds | error |
|---|---|---|---|---|---|
| tavily | Compare TCP UDP real-time video calls | HTTPStatusError |  | 0.407 | Client error '432 ' for url 'https://api.tavily.com/search' For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432 |
| tavily | Compare TCP and UDP for real-time video calls. | HTTPStatusError |  | 0.422 | Client error '432 ' for url 'https://api.tavily.com/search' For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432 |
| exa | Compare TCP and UDP for real-time video calls. | results | 6 | 1.016 |  |
| exa | Compare TCP UDP real-time video calls | results | 6 | 1.75 |  |
| jina | Compare TCP and UDP for real-time video calls. | results | 6 | 1.922 |  |
| jina | Compare TCP UDP real-time video calls | results | 6 | 2.063 |  |
| wikipedia | Compare TCP and UDP for real-time video calls. | results | 6 | 11.438 |  |
| wikipedia | Compare TCP UDP real-time video calls | results | 6 | 17.563 |  |

Retries after rate limits: 0.

## Pages picked

| rank | verdict | site | title | note | url |
|---|---|---|---|---|---|
| 1 | read | antmedia.io | TCP vs UDP: What's the Difference for Video Streaming? |  | https://antmedia.io/tcp-vs-udp-video-streaming/ |
| 2 | not needed | reddit.com | Understanding TCP, UDP and videoconferencing protocols | trying the Internet Archive copy | https://www.reddit.com/r/networking/comments/a8so2p/understanding_tcp_udp_and_videoconferencing/ |
| 3 | read | blog.webex.com | RTP Transmission: coping with real networks |  | https://blog.webex.com/engineering/rtp-transmission-coping-with-real-networks/ |
| 4 | not needed | reddit.com | Streaming UDP or TCP? : r/networking | trying the Jina Reader | https://www.reddit.com/r/networking/comments/v35i40/streaming_udp_or_tcp/ |
| 5 | read | en.wikipedia.org | Transmission Control Protocol |  | https://en.wikipedia.org/wiki/Transmission_Control_Protocol |
| 6 | read | en.wikipedia.org | User Datagram Protocol |  | https://en.wikipedia.org/wiki/User_Datagram_Protocol |
| 7 | read | hpbn.co | Browser APIs and Protocols: WebRTC - High Performance Browser Networking (O'Reilly) |  | https://hpbn.co/webrtc/ |
| 8 | read | cloudflare.com | How WebRTC works: What is WebRTC used for? |  | https://www.cloudflare.com/learning/video-streaming/how-webrtc-works/ |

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

### P2: TCP vs UDP: What's the Difference for Video Streaming? (122 words)

https://antmedia.io/tcp-vs-udp-video-streaming/  

````text
The choice between TCP and UDP depends on your specific streaming requirements. TCP’s reliability makes it ideal for video-on-demand services where buffering is acceptable. UDP’s speed advantage shines in live streaming and real-time communication where instant delivery matters more than perfect accuracy.
What Modern Protocols Build on TCP and UDP?
Several specialized streaming protocols build upon TCP and UDP foundations to optimize video delivery for specific use cases. The eight protocols that dominate professional streaming in 2026 — WebRTC, HLS, LL-HLS, RTMP, MPEG-DASH, CMAF, RTSP, and SRT — each inherit specific characteristics from their TCP or UDP transport base, which is why understanding the transport layer determines how you architect the full video streaming protocol stack for your platform.
What is WebRTC?
````

### P3: TCP vs UDP: What's the Difference for Video Streaming? (149 words)

https://antmedia.io/tcp-vs-udp-video-streaming/  

````text
Web Real-Time Communication (WebRTC) uses UDP as its transport layer, enabling browser-based video calls and live streaming with less than 500-1000 milliseconds of latency. WebRTC includes mechanisms to handle packet loss through Forward Error Correction (FEC) and selective retransmissions, addressing UDP’s reliability concerns.
Ant Media Server leverages WebRTC to deliver ultra-low latency streaming for applications requiring real-time interaction. Video conferencing, live auctions, and interactive broadcasts benefit from WebRTC’s speed while maintaining acceptable quality through adaptive bitrate streaming.
What is SRT?
Secure Reliable Transport (SRT) operates over UDP but adds reliability features typically associated with TCP. SRT implements automatic repeat request (ARQ) mechanisms to retransmit lost packets without the delays caused by TCP’s congestion control.
The protocol excels at streaming over unpredictable networks like cellular connections or congested internet links. By adjusting retransmission buffers based on network conditions, SRT maintains stream quality even when packet loss rates climb above 10%.
````

### P4: RTP Transmission: coping with real networks (59 words)

https://blog.webex.com/engineering/rtp-transmission-coping-with-real-networks/  

````text
In the previous blog we introduced the RTP format. In this blog, we will cover how RTP packets are sent across networks in the real world, and some of the challenges that can follow.
RTP Transmission
While most internet traffic is TCP-based, real-time media is generally sent over UDP instead. There are some key differences between TCP and UDP:
````

### P5: TCP vs UDP: What's the Difference for Video Streaming? (137 words)

https://antmedia.io/tcp-vs-udp-video-streaming/  

````text
What is the latency difference between TCP and UDP streaming?
UDP-based WebRTC typically achieves 0.5-2 seconds glass-to-glass latency. TCP-based HLS ranges from 10-30 seconds for standard implementations, though Low-Latency HLS can reach 3-5 seconds. SRT over UDP provides 1-3 seconds depending on configuration.
How does packet loss affect TCP versus UDP streaming?
TCP automatically retransmits lost packets, causing playback delays if packet loss is significant. UDP continues streaming without retransmission, potentially showing brief visual artifacts but maintaining timing. Protocols like SRT add selective retransmission to UDP, handling packet loss without severe delays.
Conclusion
TCP and UDP serve different streaming needs, each excelling in specific scenarios. TCP’s reliability makes it ideal for video-on-demand services and applications where complete data delivery outweighs instant transmission. UDP’s speed enables live broadcasting and real-time communication where immediacy matters more than perfect accuracy.
````

### P6: User Datagram Protocol - Wikipedia (132 words)

https://en.wikipedia.org/wiki/User_Datagram_Protocol  

````text
Applications
[edit]
Numerous key Internet applications use UDP, including: the Domain Name System (DNS), the Simple Network Management Protocol (SNMP), the Routing Information Protocol (RIP)[3] and the Dynamic Host Configuration Protocol (DHCP).
Voice and video traffic is generally transmitted using UDP. Real-time video and audio streaming protocols are designed to handle the occasional lost packets, so only slight degradation in quality occurs, compared to the large delays that would occur if lost packets were retransmitted. Because both TCP and UDP run over the same network, in the mid-2000s a few businesses found that an increase in UDP traffic from these real-time applications slightly hindered the performance of applications using TCP such as point of sale, accounting, and database systems (when TCP detects packet loss, it will throttle back its data rate usage).[14]
````

### P7: Browser APIs and Protocols: WebRTC - High Performance Browser Networking (O'Reilly) (120 words)

https://hpbn.co/webrtc/  

````text
The requirement for timeliness over reliability is the primary reason why the UDP protocol is a preferred transport for delivery of real-time data. TCP delivers a reliable, ordered stream of data: if an intermediate packet is lost, then TCP buffers all the packets after it, waits for a retransmission, and then delivers the stream in order to the application. By comparison, UDP offers the following "non-services":
- No guarantee of message delivery
- No acknowledgments, retransmissions, or timeouts.
- No guarantee of order of delivery
- No packet sequence numbers, no reordering, no head-of-line blocking.
- No connection state tracking
- No connection establishment or teardown state machines.
- No congestion control
- No built-in client or network feedback mechanisms.
````

### P8: How WebRTC works: What is WebRTC used for? (160 words)

https://www.cloudflare.com/learning/video-streaming/how-webrtc-works/  

````text
(In actual production, WebRTC does incorporate servers in order to work properly, as described above.)
WebRTC vs. WebSocket: Why use WebRTC?
WebSocket is another commonly used protocol for real-time data exchange. There are a couple of key differences between WebRTC and WebSocket that lead many app developers to prefer WebRTC for low-latency live streaming:
- **WebSocket is client-server, while WebRTC is P2P:**As explained above, this gives WebRTC a speed advantage in many cases.
- WebSocket is over TCP, while WebRTC is usually over UDP:TCP and UDP are two different transport protocols that can underlie application-layer protocols like WebRTC, WebSocket, or HTTP. To briefly summarize, TCP is more reliable but slightly slower since all packets must be delivered, while UDP is less reliable but faster since UDP does not care about packet loss. For real-time communication use cases like video chat, speed is often more important than a little bit of missing information, making UDP (and therefore WebRTC) the better choice.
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
Compare TCP and UDP for real-time video calls.

ANSWER SO FAR:
(none yet)

FACTS ALREADY VERIFIED:
(none yet)

PASSAGES:
[P1] (from RTP Transmission: coping with real networks)
UDP over TCP
When comparing TCP to UDP in the chart above, we see that UDP is a much simpler protocol, with none of the feedback and acknowledgement that makes TCP reliable and ordered. This means that media sent over UDP will generally have a significantly lower latency than TCP, so in cases where latency in important UDP is used in preference to TCP, even though doing so introduces significant complexity, coping with the lossy, out-of-order nature of UDP (see the Resilience section when it becomes available). TCP may still be used as a fallback if UDP is unavailable and may be used preferentially in cases where latency requirements are less stringent, such as unidirectional streaming over platforms such as Facebook Live.

[P2] (from TCP vs UDP: What's the Difference for Video Streaming?)
The choice between TCP and UDP depends on your specific streaming requirements. TCP’s reliability makes it ideal for video-on-demand services where buffering is acceptable. UDP’s speed advantage shines in live streaming and real-time communication where instant delivery matters more than perfect accuracy.
What Modern Protocols Build on TCP and UDP?
Several specialized streaming protocols build upon TCP and UDP foundations to optimize video delivery for specific use cases. The eight protocols that dominate professional streaming in 2026 — WebRTC, HLS, LL-HLS, RTMP, MPEG-DASH, CMAF, RTSP, and SRT — each inherit specific characteristics from their TCP or UDP transport base, which is why understanding the transport layer determines how you architect the full video streaming protocol stack for your platform.
What is WebRTC?

[P3] (from TCP vs UDP: What's the Difference for Video Streaming?)
Web Real-Time Communication (WebRTC) uses UDP as its transport layer, enabling browser-based video calls and live streaming with less than 500-1000 milliseconds of latency. WebRTC includes mechanisms to handle packet loss through Forward Error Correction (FEC) and selective retransmissions, addressing UDP’s reliability concerns.
Ant Media Server leverages WebRTC to deliver ultra-low latency streaming for applications requiring real-time interaction. Video conferencing, live auctions, and interactive broadcasts benefit from WebRTC’s speed while maintaining acceptable quality through adaptive bitrate streaming.
What is SRT?
Secure Reliable Transport (SRT) operates over UDP but adds reliability features typically associated with TCP. SRT implements automatic repeat request (ARQ) mechanisms to retransmit lost packets without the delays caused by TCP’s congestion control.
The protocol excels at streaming over unpredictable networks like cellular connections or congested internet links. By adjusting retransmission buffers based on network conditions, SRT maintains stream quality even when packet loss rates climb above 10%.

[P4] (from RTP Transmission: coping with real networks)
In the previous blog we introduced the RTP format. In this blog, we will cover how RTP packets are sent across networks in the real world, and some of the challenges that can follow.
RTP Transmission
While most internet traffic is TCP-based, real-time media is generally sent over UDP instead. There are some key differences between TCP and UDP:

[P5] (from TCP vs UDP: What's the Difference for Video Streaming?)
What is the latency difference between TCP and UDP streaming?
UDP-based WebRTC typically achieves 0.5-2 seconds glass-to-glass latency. TCP-based HLS ranges from 10-30 seconds for standard implementations, though Low-Latency HLS can reach 3-5 seconds. SRT over UDP provides 1-3 seconds depending on configuration.
How does packet loss affect TCP versus UDP streaming?
TCP automatically retransmits lost packets, causing playback delays if packet loss is significant. UDP continues streaming without retransmission, potentially showing brief visual artifacts but maintaining timing. Protocols like SRT add selective retransmission to UDP, handling packet loss without severe delays.
Conclusion
TCP and UDP serve different streaming needs, each excelling in specific scenarios. TCP’s reliability makes it ideal for video-on-demand services and applications where complete data delivery outweighs instant transmission. UDP’s speed enables live broadcasting and real-time communication where immediacy matters more than perfect accuracy.

[P6] (from User Datagram Protocol - Wikipedia)
Applications
[edit]
Numerous key Internet applications use UDP, including: the Domain Name System (DNS), the Simple Network Management Protocol (SNMP), the Routing Information Protocol (RIP)[3] and the Dynamic Host Configuration Protocol (DHCP).
Voice and video traffic is generally transmitted using UDP. Real-time video and audio streaming protocols are designed to handle the occasional lost packets, so only slight degradation in quality occurs, compared to the large delays that would occur if lost packets were retransmitted. Because both TCP and UDP run over the same network, in the mid-2000s a few businesses found that an increase in UDP traffic from these real-time applications slightly hindered the performance of applications using TCP such as point of sale, accounting, and database systems (when TCP detects packet loss, it will throttle back its data rate usage).[14]

[P7] (from Browser APIs and Protocols: WebRTC - High Performance Browser Networking (O'Reilly))
The requirement for timeliness over reliability is the primary reason why the UDP protocol is a preferred transport for delivery of real-time data. TCP delivers a reliable, ordered stream of data: if an intermediate packet is lost, then TCP buffers all the packets after it, waits for a retransmission, and then delivers the stream in order to the application. By comparison, UDP offers the following "non-services":
- No guarantee of message delivery
- No acknowledgments, retransmissions, or timeouts.
- No guarantee of order of delivery
- No packet sequence numbers, no reordering, no head-of-line blocking.
- No connection state tracking
- No connection establishment or teardown state machines.
- No congestion control
- No built-in client or network feedback mechanisms.

[P8] (from How WebRTC works: What is WebRTC used for?)
(In actual production, WebRTC does incorporate servers in order to work properly, as described above.)
WebRTC vs. WebSocket: Why use WebRTC?
WebSocket is another commonly used protocol for real-time data exchange. There are a couple of key differences between WebRTC and WebSocket that lead many app developers to prefer WebRTC for low-latency live streaming:
- **WebSocket is client-server, while WebRTC is P2P:**As explained above, this gives WebRTC a speed advantage in many cases.
- WebSocket is over TCP, while WebRTC is usually over UDP:TCP and UDP are two different transport protocols that can underlie application-layer protocols like WebRTC, WebSocket, or HTTP. To briefly summarize, TCP is more reliable but slightly slower since all packets must be delivered, while UDP is less reliable but faster since UDP does not care about packet loss. For real-time communication use cases like video chat, speed is often more important than a little bit of missing information, making UDP (and therefore WebRTC) the better choice.

````

## Errors and warnings

- search tavily (Compare TCP UDP real-time video calls): HTTPStatusError Client error '432 ' for url 'https://api.tavily.com/search'
For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432
- search tavily (Compare TCP and UDP for real-time video calls.): HTTPStatusError Client error '432 ' for url 'https://api.tavily.com/search'
For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432

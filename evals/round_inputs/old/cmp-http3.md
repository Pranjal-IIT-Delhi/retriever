# cmp-http3

**Question:** What are the main differences between HTTP/2 and HTTP/3?

Category: compare · as_of: - · mode rounds, budget standard
The system assumes you cache the prompt and schema where you host the model. Tokens: 2248 of question material; fixed apart, not in that count: system prompt 552 + schema 1782 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)).
Model requests stopped before sending: 1. Seconds: 8.7.

## Queries

1. What are the main differences between HTTP/2 and HTTP/3?
2. main differences between HTTP/2 HTTP/3

## Search calls

| provider | query | outcome | results | seconds | error |
|---|---|---|---|---|---|
| wikipedia | main differences between HTTP/2 HTTP/3 | results | 6 | 1.062 |  |
| exa | What are the main differences between HTTP/2 and HTTP/3? | results | 6 | 1.187 |  |
| tavily | main differences between HTTP/2 HTTP/3 | results | 6 | 1.234 |  |
| jina | main differences between HTTP/2 HTTP/3 | results | 6 | 1.328 |  |
| exa | main differences between HTTP/2 HTTP/3 | results | 6 | 1.359 |  |
| tavily | What are the main differences between HTTP/2 and HTTP/3? | results | 6 | 1.484 |  |
| jina | What are the main differences between HTTP/2 and HTTP/3? | results | 6 | 1.609 |  |
| wikipedia | What are the main differences between HTTP/2 and HTTP/3? | results | 6 | 1.672 |  |

Retries after rate limits: 0.

## Pages picked

| rank | verdict | site | title | note | url |
|---|---|---|---|---|---|
| 1 | read | linkedin.com | Understanding the Differences Between HTTP/2 and HTTP/3 in .NET |  | https://www.linkedin.com/pulse/understanding-differences-between-http2-http3-net-esmail-mahmoudian-bmcof |
| 2 | read | flaviocopes.com | HTTP/2 and HTTP/3: what changed and why it matters |  | https://flaviocopes.com/http2-http3 |
| 3 | read | logicmonitor.com | HTTP/2 vs. HTTP/3 |  | https://www.logicmonitor.com/deep-dive/http3-vs-http2/introduction |
| 4 | read | ably.com | HTTP/2 vs HTTP/3: A look at key differences and similarities |  | https://ably.com/topic/http-2-vs-http-3 |
| 5 | read | http3-explained.haxx.se | Comparison with HTTP/2 \| HTTP/3 explained |  | https://http3-explained.haxx.se/en/h3/h3-h2 |
| 6 | read | dev-toolbox.tech | HTTP/2 vs HTTP/3: Key Differences Explained \| DevToolbox |  | https://www.dev-toolbox.tech/tools/http-protocol-comparison/examples/http2-vs-http3-key-differences |
| 7 | read | en.wikipedia.org | HTTP/2 |  | https://en.wikipedia.org/wiki/HTTP/2 |

## Search results not picked

(none)

## Passages selected

Finding: error APIStatusError: Error code: 418 - round input dump: not sent to a model

### P1: Understanding the Differences Between HTTP/2 and HTTP/3 in .NET (162 words)

https://www.linkedin.com/pulse/understanding-differences-between-http2-http3-net-esmail-mahmoudian-bmcof  

````text
Understanding the Differences Between HTTP/2 and HTTP/3 in .NET
Introduction
In the ever-evolving landscape of web development, understanding the differences between HTTP/2 and HTTP/3 is crucial for developers, especially those working with .NET. Both protocols aim to improve web performance, but they do so in different ways. This article explores the key differences between HTTP/2 and HTTP/3 and their impact on .NET applications.
HTTP/2: The Evolution of HTTP/1.1
HTTP/2 was designed to address the inefficiencies of HTTP/1.1, which required a new connection for each request. By allowing multiple requests and responses over a single connection, HTTP/2 significantly improved speed and efficiency. It introduced features like header compression and server push to enhance performance.
HTTP/3: The Next Generation
HTTP/3 builds on the foundation laid by HTTP/2 but introduces several improvements. The most notable change is the adoption of the QUIC transport protocol, which replaces TCP with UDP. This change reduces latency and avoids head-of-line blocking issues, leading to faster and more reliable connections.
````

### P2: HTTP/2 vs HTTP/3: Key Differences Explained (337 words)

https://www.dev-toolbox.tech/tools/http-protocol-comparison/examples/http2-vs-http3-key-differences  

````text
HTTP/2 vs HTTP/3: Key Differences Explained
Understand the fundamental differences between HTTP/2 and HTTP/3, including transport protocol, head-of-line blocking, and connection setup. A comprehensive guide for web developers.
Detailed Explanation
HTTP/2 vs HTTP/3: What Changed and Why
HTTP/2 and HTTP/3 represent two generations of the same evolution: making the web faster and more efficient. While they share the same semantics (headers, methods, status codes), they differ fundamentally in how data is transported.
Transport Layer: TCP vs QUIC
HTTP/2 runs on TCP, the same reliable transport protocol used since the early internet. TCP guarantees in-order delivery of bytes, which is both its strength and its weakness for multiplexed protocols.
HTTP/3 runs on QUIC, a new transport protocol built on top of UDP. QUIC provides its own reliability, congestion control, and encryption — essentially replacing both TCP and TLS as separate layers.
HTTP/2 stack:          HTTP/3 stack:
┌───────────┐      ┌───────────┐
│  HTTP/2   │      │  HTTP/3   │
├───────────┤      ├───────────┤
│  TLS 1.2+ │      │  QUIC     │
├───────────┤      │ (TLS 1.3) │
│   TCP     │      ├───────────┤
└───────────┘      │   UDP     │
                   └───────────┘
Head-of-Line Blocking
The most impactful difference is how each protocol handles packet loss. In HTTP/2, a single lost TCP packet blocks all streams because TCP delivers bytes in order. In HTTP/3, QUIC streams are independent — a lost packet on stream A does not block streams B, C, or D.
Connection Setup
HTTP/2 requires a TCP handshake (1 RTT) plus a TLS handshake (1-2 RTT). HTTP/3 combines transport and crypto into QUIC, achieving 1-RTT connections on first visit and 0-RTT on subsequent visits.
Header Compression
HTTP/2 uses HPACK, which maintains a shared dynamic table. HTTP/3 uses QPACK, which is redesigned to work correctly even when packets arrive out of order (a necessity since QUIC does not guarantee in-order delivery across streams).
Use Case
This comparison is essential for any team evaluating whether to adopt HTTP/3. Understanding these differences helps you predict performance improvements, plan server infrastructure changes (UDP port 443, QUIC-capable load balancers), and set realistic expectations for mobile and high-latency users.
````

### P3: Comparison with HTTP/2 \| HTTP/3 explained (251 words)

https://http3-explained.haxx.se/en/h3/h3-h2  

````text
Comparison with HTTP/2
HTTP/3 is designed for QUIC, which is a transport protocol that handles streams by itself.
HTTP/2 is designed for TCP, and therefore handles streams in the HTTP layer.
Similarities
The two protocols offer clients virtually identical feature sets.
- Both protocols offer server push support
- Both protocols have header compression, and QPACK and HPACK are similar in design.
- Both protocols offer multiplexing over a single connection using streams
Differences
The differences are in the details and primarily there thanks to HTTP/3's use of QUIC:
- HTTP/3 has better and more likely to work early data support thanks to QUIC's 0-RTT handshakes, while TCP Fast Open and TLS usually sends less data and often faces problems.
- HTTP/3 has much faster handshakes thanks to QUIC vs TCP + TLS.
- HTTP/3 does not exist in an insecure or unencrypted version. HTTP/2 can be implemented and used without HTTPS - even if this is rare on the Internet.
- HTTP/2 can be negotiated directly in a TLS handshake with the ALPN extension, while HTTP/3 is over QUIC so it needs an Alt-Svc: header response first to inform the client about this fact.
- The base HTTP/3 specification doesn't define prioritization itself. The HTTP/2 approach to prioritization has been deemed too complicated and is deprecated by the latest revision of the HTTP/2 specification RFC 9113. A simpler alternative, the Extensible Prioritization Scheme for HTTP (RFC 9218), has been published separately, which can be used in both HTTP/2 and HTTP/3.
````

### P4: HTTP/2 - Wikipedia (137 words)

https://en.wikipedia.org/wiki/HTTP/2  

````text
HTTP/2 (originally named HTTP/2.0) is a major revision of the HTTP network protocol used by the World Wide Web. It was derived from the earlier experimental SPDY protocol, originally developed by Google.[1][2] HTTP/2 was developed by the HTTP Working Group (also called httpbis, where "bis" means "twice" in Latin) of the Internet Engineering Task Force (IETF).[3][4][5] HTTP/2 was the first new version of HTTP since HTTP/1.1, which was standardized in RFC 2068 in 1997. The Working Group presented HTTP/2 to the Internet Engineering Steering Group (IESG) for consideration as a Proposed Standard in December 2014,[6][7] and IESG approved it to publish as Proposed Standard on February 17, 2015 (and was updated in February 2020 in regard to TLS 1.3 and again in June 2022). The initial HTTP/2 specification was published as RFC 7540 on May 14, 2015.[8]
````

### P5: HTTP/2 vs HTTP/3: A look at key differences and similarities (140 words)

https://ably.com/topic/http-2-vs-http-3  

````text
In terms of syntax and semantic structure, HTTP/3 is similar to HTTP/2. HTTP/3 engages in the same kinds of request/response message exchanges, with a data format that contains methods, headers, status codes, and body. However, a significant difference HTTP/3 introduces is in the stacking order of protocol layers on top of UDP, as shown in the following diagram.

Source: Kinsta
The following table compares the features and capabilities of HTTP/2 with HTTP/3:


An overview of HTTP/2
HTTP/2 is an extension of HTTP/1.1, not a replacement for it. The application semantics remain the same, with the same HTTP methods, status codes, URIs, and header fields.
Every HTTP/2 connection starts as HTTP/1.1 and the connection upgrades if the client supports HTTP/2. HTTP/2 uses a single TCP connection between the client and the server, which remains open for the duration of the interaction.
````

### P6: HTTP/2 vs. HTTP/3 (123 words)

https://www.logicmonitor.com/deep-dive/http3-vs-http2/introduction  

````text
The rest of this article explores these differences in detail.
Protocol
The main distinction between HTTP/2 and HTTP/3 lies in their underlying transport protocols, TCP and QUIC. HTTP/2 over TCP, the backbone of Internet communication for decades, offers reliable, ordered delivery of a byte stream between applications. However, it has particular challenges.
HTTP/2 TCP limitations
Most TCP flavors implemented nowadays ensure data integrity by requiring that packets be processed in order. In any case, independent of the TCP flavor, the application layer won’t be able to read the results being transmitted until they are received in sequence. If a packet is lost, subsequent packets must wait until the missing packet is retransmitted and received. This causes delays and head-of-line blocking in multiplexed connections.
````

### P7: HTTP/2 and HTTP/3: what changed and why it matters (124 words)

https://flaviocopes.com/http2-http3  

````text
That’s the short summary, though it doesn’t show why those changes matter when a real page loads. We’ll start with the problem HTTP/1.1 ran into, follow one page load through all three versions, and wrap up with the choices you should make on a modern site.
Here’s a quick look at how the three versions compare:
What is the difference between HTTP/2 and HTTP/3?
The main difference between HTTP/2 and HTTP/3 is the transport underneath. HTTP/2 multiplexes many requests over one TCP connection, so a single lost packet can stall every stream sharing it. HTTP/3 runs the same HTTP over QUIC on top of UDP, where a lost packet normally stalls only the stream it belongs to, and QUIC also sets up connections faster.
````

### P8: Understanding the Differences Between HTTP/2 and HTTP/3 in .NET (136 words)

https://www.linkedin.com/pulse/understanding-differences-between-http2-http3-net-esmail-mahmoudian-bmcof  

````text
Key Differences
          
      
        
    Transport Protocol: HTTP/2 uses TCP, while HTTP/3 uses QUIC.
    Connection Establishment: HTTP/2 relies on the TCP three-way handshake, which can add latency. HTTP/3 combines cryptographic and transport handshakes, reducing connection establishment time.
    Multiplexing: Both protocols support multiplexing, but HTTP/3 optimizes this capability further.
    Security: HTTP/2 encourages TLS for encryption but does not require it. HTTP/3 incorporates TLS 1.3 by default, enhancing security.
    Error Recovery: HTTP/3 introduces novel error recovery features like forward error correction (FEC), minimizing congestion and packet loss.
    Mobility: HTTP/3 supports connection migration, making it more suitable for mobile networks.
      
Impact on .NET Applications
For .NET developers, the transition from HTTP/2 to HTTP/3 means improved performance and reliability for web applications. The faster connection setup and enhanced security features of HTTP/3 can lead to better user experiences and more efficient resource utilization.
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
What are the main differences between HTTP/2 and HTTP/3?

ANSWER SO FAR:
(none yet)

FACTS ALREADY VERIFIED:
(none yet)

PASSAGES:
[P1] (from Understanding the Differences Between HTTP/2 and HTTP/3 in .NET)
Understanding the Differences Between HTTP/2 and HTTP/3 in .NET
Introduction
In the ever-evolving landscape of web development, understanding the differences between HTTP/2 and HTTP/3 is crucial for developers, especially those working with .NET. Both protocols aim to improve web performance, but they do so in different ways. This article explores the key differences between HTTP/2 and HTTP/3 and their impact on .NET applications.
HTTP/2: The Evolution of HTTP/1.1
HTTP/2 was designed to address the inefficiencies of HTTP/1.1, which required a new connection for each request. By allowing multiple requests and responses over a single connection, HTTP/2 significantly improved speed and efficiency. It introduced features like header compression and server push to enhance performance.
HTTP/3: The Next Generation
HTTP/3 builds on the foundation laid by HTTP/2 but introduces several improvements. The most notable change is the adoption of the QUIC transport protocol, which replaces TCP with UDP. This change reduces latency and avoids head-of-line blocking issues, leading to faster and more reliable connections.

[P2] (from HTTP/2 vs HTTP/3: Key Differences Explained)
HTTP/2 vs HTTP/3: Key Differences Explained
Understand the fundamental differences between HTTP/2 and HTTP/3, including transport protocol, head-of-line blocking, and connection setup. A comprehensive guide for web developers.
Detailed Explanation
HTTP/2 vs HTTP/3: What Changed and Why
HTTP/2 and HTTP/3 represent two generations of the same evolution: making the web faster and more efficient. While they share the same semantics (headers, methods, status codes), they differ fundamentally in how data is transported.
Transport Layer: TCP vs QUIC
HTTP/2 runs on TCP, the same reliable transport protocol used since the early internet. TCP guarantees in-order delivery of bytes, which is both its strength and its weakness for multiplexed protocols.
HTTP/3 runs on QUIC, a new transport protocol built on top of UDP. QUIC provides its own reliability, congestion control, and encryption — essentially replacing both TCP and TLS as separate layers.
HTTP/2 stack:          HTTP/3 stack:
┌───────────┐      ┌───────────┐
│  HTTP/2   │      │  HTTP/3   │
├───────────┤      ├───────────┤
│  TLS 1.2+ │      │  QUIC     │
├───────────┤      │ (TLS 1.3) │
│   TCP     │      ├───────────┤
└───────────┘      │   UDP     │
                   └───────────┘
Head-of-Line Blocking
The most impactful difference is how each protocol handles packet loss. In HTTP/2, a single lost TCP packet blocks all streams because TCP delivers bytes in order. In HTTP/3, QUIC streams are independent — a lost packet on stream A does not block streams B, C, or D.
Connection Setup
HTTP/2 requires a TCP handshake (1 RTT) plus a TLS handshake (1-2 RTT). HTTP/3 combines transport and crypto into QUIC, achieving 1-RTT connections on first visit and 0-RTT on subsequent visits.
Header Compression
HTTP/2 uses HPACK, which maintains a shared dynamic table. HTTP/3 uses QPACK, which is redesigned to work correctly even when packets arrive out of order (a necessity since QUIC does not guarantee in-order delivery across streams).
Use Case
This comparison is essential for any team evaluating whether to adopt HTTP/3. Understanding these differences helps you predict performance improvements, plan server infrastructure changes (UDP port 443, QUIC-capable load balancers), and set realistic expectations for mobile and high-latency users.

[P3] (from Comparison with HTTP/2 | HTTP/3 explained)
Comparison with HTTP/2
HTTP/3 is designed for QUIC, which is a transport protocol that handles streams by itself.
HTTP/2 is designed for TCP, and therefore handles streams in the HTTP layer.
Similarities
The two protocols offer clients virtually identical feature sets.
- Both protocols offer server push support
- Both protocols have header compression, and QPACK and HPACK are similar in design.
- Both protocols offer multiplexing over a single connection using streams
Differences
The differences are in the details and primarily there thanks to HTTP/3's use of QUIC:
- HTTP/3 has better and more likely to work early data support thanks to QUIC's 0-RTT handshakes, while TCP Fast Open and TLS usually sends less data and often faces problems.
- HTTP/3 has much faster handshakes thanks to QUIC vs TCP + TLS.
- HTTP/3 does not exist in an insecure or unencrypted version. HTTP/2 can be implemented and used without HTTPS - even if this is rare on the Internet.
- HTTP/2 can be negotiated directly in a TLS handshake with the ALPN extension, while HTTP/3 is over QUIC so it needs an Alt-Svc: header response first to inform the client about this fact.
- The base HTTP/3 specification doesn't define prioritization itself. The HTTP/2 approach to prioritization has been deemed too complicated and is deprecated by the latest revision of the HTTP/2 specification RFC 9113. A simpler alternative, the Extensible Prioritization Scheme for HTTP (RFC 9218), has been published separately, which can be used in both HTTP/2 and HTTP/3.

[P4] (from HTTP/2 - Wikipedia)
HTTP/2 (originally named HTTP/2.0) is a major revision of the HTTP network protocol used by the World Wide Web. It was derived from the earlier experimental SPDY protocol, originally developed by Google.[1][2] HTTP/2 was developed by the HTTP Working Group (also called httpbis, where "bis" means "twice" in Latin) of the Internet Engineering Task Force (IETF).[3][4][5] HTTP/2 was the first new version of HTTP since HTTP/1.1, which was standardized in RFC 2068 in 1997. The Working Group presented HTTP/2 to the Internet Engineering Steering Group (IESG) for consideration as a Proposed Standard in December 2014,[6][7] and IESG approved it to publish as Proposed Standard on February 17, 2015 (and was updated in February 2020 in regard to TLS 1.3 and again in June 2022). The initial HTTP/2 specification was published as RFC 7540 on May 14, 2015.[8]

[P5] (from HTTP/2 vs HTTP/3: A look at key differences and similarities)
In terms of syntax and semantic structure, HTTP/3 is similar to HTTP/2. HTTP/3 engages in the same kinds of request/response message exchanges, with a data format that contains methods, headers, status codes, and body. However, a significant difference HTTP/3 introduces is in the stacking order of protocol layers on top of UDP, as shown in the following diagram.

Source: Kinsta
The following table compares the features and capabilities of HTTP/2 with HTTP/3:


An overview of HTTP/2
HTTP/2 is an extension of HTTP/1.1, not a replacement for it. The application semantics remain the same, with the same HTTP methods, status codes, URIs, and header fields.
Every HTTP/2 connection starts as HTTP/1.1 and the connection upgrades if the client supports HTTP/2. HTTP/2 uses a single TCP connection between the client and the server, which remains open for the duration of the interaction.

[P6] (from HTTP/2 vs. HTTP/3)
The rest of this article explores these differences in detail.
Protocol
The main distinction between HTTP/2 and HTTP/3 lies in their underlying transport protocols, TCP and QUIC. HTTP/2 over TCP, the backbone of Internet communication for decades, offers reliable, ordered delivery of a byte stream between applications. However, it has particular challenges.
HTTP/2 TCP limitations
Most TCP flavors implemented nowadays ensure data integrity by requiring that packets be processed in order. In any case, independent of the TCP flavor, the application layer won’t be able to read the results being transmitted until they are received in sequence. If a packet is lost, subsequent packets must wait until the missing packet is retransmitted and received. This causes delays and head-of-line blocking in multiplexed connections.

[P7] (from HTTP/2 and HTTP/3: what changed and why it matters)
That’s the short summary, though it doesn’t show why those changes matter when a real page loads. We’ll start with the problem HTTP/1.1 ran into, follow one page load through all three versions, and wrap up with the choices you should make on a modern site.
Here’s a quick look at how the three versions compare:
What is the difference between HTTP/2 and HTTP/3?
The main difference between HTTP/2 and HTTP/3 is the transport underneath. HTTP/2 multiplexes many requests over one TCP connection, so a single lost packet can stall every stream sharing it. HTTP/3 runs the same HTTP over QUIC on top of UDP, where a lost packet normally stalls only the stream it belongs to, and QUIC also sets up connections faster.

[P8] (from Understanding the Differences Between HTTP/2 and HTTP/3 in .NET)
Key Differences
          
      
        
    Transport Protocol: HTTP/2 uses TCP, while HTTP/3 uses QUIC.
    Connection Establishment: HTTP/2 relies on the TCP three-way handshake, which can add latency. HTTP/3 combines cryptographic and transport handshakes, reducing connection establishment time.
    Multiplexing: Both protocols support multiplexing, but HTTP/3 optimizes this capability further.
    Security: HTTP/2 encourages TLS for encryption but does not require it. HTTP/3 incorporates TLS 1.3 by default, enhancing security.
    Error Recovery: HTTP/3 introduces novel error recovery features like forward error correction (FEC), minimizing congestion and packet loss.
    Mobility: HTTP/3 supports connection migration, making it more suitable for mobile networks.
      
Impact on .NET Applications
For .NET developers, the transition from HTTP/2 to HTTP/3 means improved performance and reliability for web applications. The faster connection setup and enhanced security features of HTTP/3 can lead to better user experiences and more efficient resource utilization.

````

## Errors and warnings

(none)

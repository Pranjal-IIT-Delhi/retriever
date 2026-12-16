# cmp-http3

**Question:** What are the main differences between HTTP/2 and HTTP/3?

Category: compare · as_of: - · mode rounds, budget standard
The system assumes you cache the prompt and schema where you host the model. Tokens: 2104 of question material; fixed apart, not in that count: system prompt 552 + schema 1782 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)).
Model requests stopped before sending: 1. Seconds: 18.0.

## Queries

1. What are the main differences between HTTP/2 and HTTP/3?
2. main differences between HTTP/2 HTTP/3

## Search calls

| provider | query | outcome | results | seconds | error |
|---|---|---|---|---|---|
| wikipedia | main differences between HTTP/2 HTTP/3 | results | 6 | 1.0 |  |
| tavily | What are the main differences between HTTP/2 and HTTP/3? | results | 6 | 1.203 |  |
| exa | What are the main differences between HTTP/2 and HTTP/3? | results | 6 | 1.406 |  |
| wikipedia | What are the main differences between HTTP/2 and HTTP/3? | results | 6 | 1.5 |  |
| tavily | main differences between HTTP/2 HTTP/3 | results | 6 | 1.75 |  |
| jina | What are the main differences between HTTP/2 and HTTP/3? | results | 6 | 2.0 |  |
| exa | main differences between HTTP/2 HTTP/3 | results | 6 | 2.094 |  |
| jina | main differences between HTTP/2 HTTP/3 | results | 6 | 3.407 |  |

Retries after rate limits: 0.

## Pages picked

| rank | verdict | site | title | note | url |
|---|---|---|---|---|---|
| 1 | read | ably.com | HTTP/2 vs HTTP/3: A look at key differences and similarities |  | https://ably.com/topic/http-2-vs-http-3 |
| 2 | read | logicmonitor.com | HTTP/2 vs. HTTP/3 |  | https://www.logicmonitor.com/deep-dive/http3-vs-http2/introduction |
| 3 | read | http3-explained.haxx.se | Comparison with HTTP/2 \| HTTP/3 explained |  | https://http3-explained.haxx.se/en/h3/h3-h2 |
| 4 | read | dev-toolbox.tech | HTTP/2 vs HTTP/3: Key Differences Explained \| DevToolbox |  | https://www.dev-toolbox.tech/tools/http-protocol-comparison/examples/http2-vs-http3-key-differences |
| 5 | read | debugbear.com | HTTP/3 vs HTTP/2 Performance: Is the Upgrade Worth It? \| DebugBear |  | https://www.debugbear.com/blog/http3-vs-http2-performance |
| 6 | read | en.wikipedia.org | HTTP/2 |  | https://en.wikipedia.org/wiki/HTTP/2 |
| 7 | read | httpwg.org | RFC 9114 - HTTP/3 |  | https://httpwg.org/specs/rfc9114 |
| 8 | read | learn.microsoft.com | Use HTTP/3 with the ASP.NET Core Kestrel web server |  | https://learn.microsoft.com/en-us/aspnet/core/fundamentals/servers/kestrel/http3?view=aspnetcore-9.0 |

## Search results not picked

(none)

## Passages selected

Finding: error APIStatusError: Error code: 418 - round input dump: not sent to a model

### P1: HTTP/3 vs HTTP/2 Performance: Is the Upgrade Worth It? \| DebugBear (127 words)

https://www.debugbear.com/blog/http3-vs-http2-performance  

````text
HTTP/3 vs HTTP/2: What Are the Main Performance Differences?
HTTP/3 provides the same features as HTTP/2. The performance differences come from how HTTP messages are packaged and transported across the internet — from the 'how' rather than the 'what'.
While HTTP/2 relies on the TCP protocol for transport, HTTP/3 uses the newer QUIC protocol, which approaches data transmission in a fundamentally different way. The goal of this switch was to make HTTP/2's features work more efficiently and speed up network communication (which sometimes happens, sometimes doesn't under real-world conditions).
HTTP/3's main web performance benefits over HTTP/2 are as follows:
Faster Connection Setup
HTTP/2 requires separate handshakes for transport and authentication, which typically takes 2-3 round trips between server and browser before any actual data can be sent.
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

### P4: HTTP/3 vs HTTP/2 Performance: Is the Upgrade Worth It? \| DebugBear (120 words)

https://www.debugbear.com/blog/http3-vs-http2-performance  

````text
While HTTP/2 delivered major performance gains over HTTP/1.1, the differences between HTTP/3 vs HTTP/2 are more subtle.
HTTP/3 doesn't add new functionality to HTTP/2 — instead, it adapts HTTP/2's existing features to work with QUIC, a next-generation transport protocol.
Real-world performance differences between HTTP/3 vs HTTP/2 depend on several factors, such as the geographical distance between client and server, network quality, the number of files the page needs to download, whether it's a first-time visit to the domain, and others.
If you're interested in the technical details, check out our in-depth guide to the HTTP/3 and QUIC protocols — in this article, we'll look into when it's worth adding HTTP/3 support to your website from an SEO and business standpoint.
````

### P5: HTTP/2 vs. HTTP/3 (123 words)

https://www.logicmonitor.com/deep-dive/http3-vs-http2/introduction  

````text
The rest of this article explores these differences in detail.
Protocol
The main distinction between HTTP/2 and HTTP/3 lies in their underlying transport protocols, TCP and QUIC. HTTP/2 over TCP, the backbone of Internet communication for decades, offers reliable, ordered delivery of a byte stream between applications. However, it has particular challenges.
HTTP/2 TCP limitations
Most TCP flavors implemented nowadays ensure data integrity by requiring that packets be processed in order. In any case, independent of the TCP flavor, the application layer won’t be able to read the results being transmitted until they are received in sequence. If a packet is lost, subsequent packets must wait until the missing packet is retransmitted and received. This causes delays and head-of-line blocking in multiplexed connections.
````

### P6: HTTP/2 vs HTTP/3: A look at key differences and similarities (140 words)

https://ably.com/topic/http-2-vs-http-3  

````text
In terms of syntax and semantic structure, HTTP/3 is similar to HTTP/2. HTTP/3 engages in the same kinds of request/response message exchanges, with a data format that contains methods, headers, status codes, and body. However, a significant difference HTTP/3 introduces is in the stacking order of protocol layers on top of UDP, as shown in the following diagram.

Source: Kinsta
The following table compares the features and capabilities of HTTP/2 with HTTP/3:


An overview of HTTP/2
HTTP/2 is an extension of HTTP/1.1, not a replacement for it. The application semantics remain the same, with the same HTTP methods, status codes, URIs, and header fields.
Every HTTP/2 connection starts as HTTP/1.1 and the connection upgrades if the client supports HTTP/2. HTTP/2 uses a single TCP connection between the client and the server, which remains open for the duration of the interaction.
````

### P7: HTTP/2 vs. HTTP/3 (121 words)

https://www.logicmonitor.com/deep-dive/http3-vs-http2/introduction  

````text
The Internet has witnessed a remarkable transformation from the slow-loading pages in the early days to the lightning-fast web experiences today. The limitations of the early HTTP/1.1 protocol became evident very quickly; each request required a new connection, leading to inefficiencies and slower page loads. HTTP/2 addressed these limitations by allowing multiple requests and responses over a single connection to improve speed and efficiency.
HTTP/3 is the next phase of web communication. It overcomes some significant shortcomings of HTTP/2 to better meet the requirements of real-time communication use cases. It brings benefits like reduced connection establishment time, improved security measures, and enhanced performance.
This article explores key differences between HTTP/2 and HTTP/3 and its impact on application performance and user experience.
````

### P8: HTTP/2 vs HTTP/3: A look at key differences and similarities (131 words)

https://ably.com/topic/http-2-vs-http-3  

````text
That pesky Head of Line Blocking again
HTTP/2 addressed HTTP-level head-of-line blocking problem by allowing resources to be sent multiplexed, broken up into chunks simultaneously over the same connection. However, TCP-level head-of-the line blocking can still occur as packets get lost and have to get resent in the correct order all over again.
How is HTTP/2 different from HTTP/3?
The aim of HTTP/3 is to provide fast, reliable, and secure web connections across all forms of devices by resolving transport-related issues of HTTP/2. To do this, it uses a different transport layer network protocol called QUIC, originally developed by Google.
The fundamental difference between HTTP/2 and HTTP/3 is that HTTP/3 runs over QUIC, and QUIC runs over connectionless UDP instead of the connection-oriented TCP (used by all previous versions of HTTP).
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
[P1] (from HTTP/3 vs HTTP/2 Performance: Is the Upgrade Worth It? | DebugBear)
HTTP/3 vs HTTP/2: What Are the Main Performance Differences?
HTTP/3 provides the same features as HTTP/2. The performance differences come from how HTTP messages are packaged and transported across the internet — from the 'how' rather than the 'what'.
While HTTP/2 relies on the TCP protocol for transport, HTTP/3 uses the newer QUIC protocol, which approaches data transmission in a fundamentally different way. The goal of this switch was to make HTTP/2's features work more efficiently and speed up network communication (which sometimes happens, sometimes doesn't under real-world conditions).
HTTP/3's main web performance benefits over HTTP/2 are as follows:
Faster Connection Setup
HTTP/2 requires separate handshakes for transport and authentication, which typically takes 2-3 round trips between server and browser before any actual data can be sent.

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

[P4] (from HTTP/3 vs HTTP/2 Performance: Is the Upgrade Worth It? | DebugBear)
While HTTP/2 delivered major performance gains over HTTP/1.1, the differences between HTTP/3 vs HTTP/2 are more subtle.
HTTP/3 doesn't add new functionality to HTTP/2 — instead, it adapts HTTP/2's existing features to work with QUIC, a next-generation transport protocol.
Real-world performance differences between HTTP/3 vs HTTP/2 depend on several factors, such as the geographical distance between client and server, network quality, the number of files the page needs to download, whether it's a first-time visit to the domain, and others.
If you're interested in the technical details, check out our in-depth guide to the HTTP/3 and QUIC protocols — in this article, we'll look into when it's worth adding HTTP/3 support to your website from an SEO and business standpoint.

[P5] (from HTTP/2 vs. HTTP/3)
The rest of this article explores these differences in detail.
Protocol
The main distinction between HTTP/2 and HTTP/3 lies in their underlying transport protocols, TCP and QUIC. HTTP/2 over TCP, the backbone of Internet communication for decades, offers reliable, ordered delivery of a byte stream between applications. However, it has particular challenges.
HTTP/2 TCP limitations
Most TCP flavors implemented nowadays ensure data integrity by requiring that packets be processed in order. In any case, independent of the TCP flavor, the application layer won’t be able to read the results being transmitted until they are received in sequence. If a packet is lost, subsequent packets must wait until the missing packet is retransmitted and received. This causes delays and head-of-line blocking in multiplexed connections.

[P6] (from HTTP/2 vs HTTP/3: A look at key differences and similarities)
In terms of syntax and semantic structure, HTTP/3 is similar to HTTP/2. HTTP/3 engages in the same kinds of request/response message exchanges, with a data format that contains methods, headers, status codes, and body. However, a significant difference HTTP/3 introduces is in the stacking order of protocol layers on top of UDP, as shown in the following diagram.

Source: Kinsta
The following table compares the features and capabilities of HTTP/2 with HTTP/3:


An overview of HTTP/2
HTTP/2 is an extension of HTTP/1.1, not a replacement for it. The application semantics remain the same, with the same HTTP methods, status codes, URIs, and header fields.
Every HTTP/2 connection starts as HTTP/1.1 and the connection upgrades if the client supports HTTP/2. HTTP/2 uses a single TCP connection between the client and the server, which remains open for the duration of the interaction.

[P7] (from HTTP/2 vs. HTTP/3)
The Internet has witnessed a remarkable transformation from the slow-loading pages in the early days to the lightning-fast web experiences today. The limitations of the early HTTP/1.1 protocol became evident very quickly; each request required a new connection, leading to inefficiencies and slower page loads. HTTP/2 addressed these limitations by allowing multiple requests and responses over a single connection to improve speed and efficiency.
HTTP/3 is the next phase of web communication. It overcomes some significant shortcomings of HTTP/2 to better meet the requirements of real-time communication use cases. It brings benefits like reduced connection establishment time, improved security measures, and enhanced performance.
This article explores key differences between HTTP/2 and HTTP/3 and its impact on application performance and user experience.

[P8] (from HTTP/2 vs HTTP/3: A look at key differences and similarities)
That pesky Head of Line Blocking again
HTTP/2 addressed HTTP-level head-of-line blocking problem by allowing resources to be sent multiplexed, broken up into chunks simultaneously over the same connection. However, TCP-level head-of-the line blocking can still occur as packets get lost and have to get resent in the correct order all over again.
How is HTTP/2 different from HTTP/3?
The aim of HTTP/3 is to provide fast, reliable, and secure web connections across all forms of devices by resolving transport-related issues of HTTP/2. To do this, it uses a different transport layer network protocol called QUIC, originally developed by Google.
The fundamental difference between HTTP/2 and HTTP/3 is that HTTP/3 runs over QUIC, and QUIC runs over connectionless UDP instead of the connection-oriented TCP (used by all previous versions of HTTP).

````

## Errors and warnings

(none)

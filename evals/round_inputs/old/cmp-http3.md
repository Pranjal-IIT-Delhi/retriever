# cmp-http3

**Question:** What are the main differences between HTTP/2 and HTTP/3?

Category: compare · as_of: - · mode rounds, budget standard
Input tokens: 2732 (system 552, user 2180; tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)). Schema in the request: 1782 tokens.
Model requests stopped before sending: 1. Seconds: 8.5.

## Queries

1. What are the main differences between HTTP/2 and HTTP/3?
2. main differences between HTTP/2 HTTP/3

## Search calls

| provider | query | outcome | results | seconds | error |
|---|---|---|---|---|---|
| exa | What are the main differences between HTTP/2 and HTTP/3? | results | 6 | 1.266 |  |
| wikipedia | main differences between HTTP/2 HTTP/3 | results | 6 | 1.266 |  |
| exa | main differences between HTTP/2 HTTP/3 | results | 6 | 1.297 |  |
| tavily | main differences between HTTP/2 HTTP/3 | results | 6 | 1.703 |  |
| wikipedia | What are the main differences between HTTP/2 and HTTP/3? | results | 6 | 1.75 |  |
| tavily | What are the main differences between HTTP/2 and HTTP/3? | results | 6 | 1.766 |  |
| jina | main differences between HTTP/2 HTTP/3 | results | 6 | 2.828 |  |
| jina | What are the main differences between HTTP/2 and HTTP/3? | results | 6 | 3.547 |  |

Retries after rate limits: 0.

## Pages picked

| rank | verdict | site | title | note | url |
|---|---|---|---|---|---|
| 1 | read | logicmonitor.com | HTTP/2 vs. HTTP/3 |  | https://www.logicmonitor.com/deep-dive/http3-vs-http2/introduction |
| 2 | read | ably.com | HTTP/2 vs HTTP/3: A look at key differences and similarities |  | https://ably.com/topic/http-2-vs-http-3 |
| 3 | read | http3-explained.haxx.se | Comparison with HTTP/2 \| HTTP/3 explained |  | https://http3-explained.haxx.se/en/h3/h3-h2 |
| 4 | read | dev-toolbox.tech | HTTP/2 vs HTTP/3: Key Differences Explained \| DevToolbox |  | https://www.dev-toolbox.tech/tools/http-protocol-comparison/examples/http2-vs-http3-key-differences |
| 5 | read | khimananda.com | HTTP/2 vs HTTP/3 and QUIC: Practical Guide 2026 |  | https://khimananda.com/blog/http-2-vs-http-3-and-quic |
| 6 | read | fastly.com | What Is HTTP/3? Key Features, Benefits - Fastly \| Fastly |  | https://www.fastly.com/learning/what-is-http-3 |
| 7 | read | en.wikipedia.org | HTTP/2 |  | https://en.wikipedia.org/wiki/HTTP/2 |
| 8 | read | learn.microsoft.com | Use HTTP/3 with the ASP.NET Core Kestrel web server |  | https://learn.microsoft.com/en-us/aspnet/core/fundamentals/servers/kestrel/http3?view=aspnetcore-9.0 |

## Search results not picked

(none)

## Passages selected

Finding: error APIStatusError: Error code: 418 - round input dump: not sent to a model

### P1: HTTP/2 vs HTTP/3: Key Differences Explained (337 words)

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

### P2: Comparison with HTTP/2 \| HTTP/3 explained (251 words)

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

### P3: HTTP/2 vs. HTTP/3 (123 words)

https://www.logicmonitor.com/deep-dive/http3-vs-http2/introduction  

````text
The rest of this article explores these differences in detail.
Protocol
The main distinction between HTTP/2 and HTTP/3 lies in their underlying transport protocols, TCP and QUIC. HTTP/2 over TCP, the backbone of Internet communication for decades, offers reliable, ordered delivery of a byte stream between applications. However, it has particular challenges.
HTTP/2 TCP limitations
Most TCP flavors implemented nowadays ensure data integrity by requiring that packets be processed in order. In any case, independent of the TCP flavor, the application layer won’t be able to read the results being transmitted until they are received in sequence. If a packet is lost, subsequent packets must wait until the missing packet is retransmitted and received. This causes delays and head-of-line blocking in multiplexed connections.
````

### P4: HTTP/2 vs HTTP/3: A look at key differences and similarities (140 words)

https://ably.com/topic/http-2-vs-http-3  

````text
In terms of syntax and semantic structure, HTTP/3 is similar to HTTP/2. HTTP/3 engages in the same kinds of request/response message exchanges, with a data format that contains methods, headers, status codes, and body. However, a significant difference HTTP/3 introduces is in the stacking order of protocol layers on top of UDP, as shown in the following diagram.
Source: Kinsta
The following table compares the features and capabilities of HTTP/2 with HTTP/3:
An overview of HTTP/2
HTTP/2 is an extension of HTTP/1.1, not a replacement for it. The application semantics remain the same, with the same HTTP methods, status codes, URIs, and header fields.
Every HTTP/2 connection starts as HTTP/1.1 and the connection upgrades if the client supports HTTP/2. HTTP/2 uses a single TCP connection between the client and the server, which remains open for the duration of the interaction.
````

### P5: Use HTTP/3 with the ASP.NET Core Kestrel web server (123 words)

https://learn.microsoft.com/en-us/aspnet/core/fundamentals/servers/kestrel/http3?view=aspnetcore-9.0  

````text
The key differences from HTTP/2 to HTTP/3 are:
- Transport Protocol: HTTP/3 uses QUIC instead of TCP. QUIC offers improved performance, lower latency, and better reliability, especially on mobile and lossy networks.
- Head-of-Line Blocking: HTTP/2 can suffer from head-of-line blocking at the TCP level, where a delay in one stream can affect others. HTTP/3, with QUIC, provides independent streams, so packet loss in one stream doesn't stall others.
- Connection Establishment: HTTP/3 with QUIC can establish connections faster, as it combines transport and encryption handshakes.
- Encryption: HTTP/3 mandates TLS 1.3 encryption, providing enhanced security by default, whereas it's optional in HTTP/2.
- Multiplexing: While both support multiplexing, HTTP/3's implementation with QUIC is more efficient and avoids the TCP-level head-of-line blocking issues.
````

### P6: What Is HTTP/3? Key Features, Benefits - Fastly \| Fastly (125 words)

https://www.fastly.com/learning/what-is-http-3  

````text
In many real-world scenarios, HTTP/3 can reduce latency and page load times, particularly when network conditions are less than ideal. Because QUIC handles packet loss more efficiently and establishes connections more quickly, users may experience faster content delivery and more consistent performance.
HTTP/3 is particularly beneficial in environments where:
- Mobile connectivity is common
- High latency networks are involved
- Packet loss occurs frequently
- Multiple resources are loaded simultaneously
Keep in mind that websites that are already highly optimized may see smaller improvements compared to those operating on more challenging network conditions.
How is HTTP/3 different from HTTP/1.1 and HTTP/2?
The main difference between HTTP/2 and HTTP/3 is the underlying transport protocol. The chart below describes the key differences between HTTP/3 vs. HTTP/2.
````

### P7: What Is HTTP/3? Key Features, Benefits - Fastly \| Fastly (129 words)

https://www.fastly.com/learning/what-is-http-3  

````text
What is HTTP/3?
HTTP/3 is the most current version of the Hypertext Transfer Protocol (HTTP), which is the protocol used to transfer data between web browsers and websites. Protocols are a set of rules or standards that dictate how data or information is transmitted, received, and interpreted between devices, systems, or parties.
HTTP/3 improves how data is delivered across the internet by using a newer transport protocol called QUIC, instead of the traditional TCP used by HTTP/1.1 and HTTP/2. HTTP/3 was designed to make websites more reliable, more secure, and faster to load. This is especially true for networks with high latency or packet loss (like mobile networks).
In simplest terms, HTTP/3 is an update to existing versions of HTTP aimed at providing faster and more secure web experiences.
````

### P8: What Is HTTP/3? Key Features, Benefits - Fastly \| Fastly (169 words)

https://www.fastly.com/learning/what-is-http-3  

````text
Both HTTP/1.1 and HTTP/2 rely on TCP, which was previously the traditional transport protocol for internet traffic. While HTTP/2 introduced major improvements like multiplexing multiple requests over a single connection, it still had some limitations from TCP.
HTTP/3 replaces TCP with QUIC, a modern transport protocol designed to improve performance. Because QUIC handles many features like encryption, congestion control, and connection management directly at the transport layer, HTTP/3 can reduce delays and recover more efficiently from network disruptions.
Do browsers support HTTP/3?
Yes. Most modern browsers now support HTTP/3 and can automatically use it when it is available.
Major browsers that support HTTP/3 include:
- Google Chrome
- Microsoft Edge
- Mozilla Firefox
- Apple Safari
Browsers use a mechanism called protocol negotiation to determine the best supported protocol between the client and server. If HTTP/3 is available, the browser will typically use it automatically. If not, it will fall back to HTTP/2 or HTTP/1.1, all without the person browsing being aware of this activity occurring behind the browser.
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
[P1] (from HTTP/2 vs HTTP/3: Key Differences Explained)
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

[P2] (from Comparison with HTTP/2 | HTTP/3 explained)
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

[P3] (from HTTP/2 vs. HTTP/3)
The rest of this article explores these differences in detail.
Protocol
The main distinction between HTTP/2 and HTTP/3 lies in their underlying transport protocols, TCP and QUIC. HTTP/2 over TCP, the backbone of Internet communication for decades, offers reliable, ordered delivery of a byte stream between applications. However, it has particular challenges.
HTTP/2 TCP limitations
Most TCP flavors implemented nowadays ensure data integrity by requiring that packets be processed in order. In any case, independent of the TCP flavor, the application layer won’t be able to read the results being transmitted until they are received in sequence. If a packet is lost, subsequent packets must wait until the missing packet is retransmitted and received. This causes delays and head-of-line blocking in multiplexed connections.

[P4] (from HTTP/2 vs HTTP/3: A look at key differences and similarities)
In terms of syntax and semantic structure, HTTP/3 is similar to HTTP/2. HTTP/3 engages in the same kinds of request/response message exchanges, with a data format that contains methods, headers, status codes, and body. However, a significant difference HTTP/3 introduces is in the stacking order of protocol layers on top of UDP, as shown in the following diagram.
Source: Kinsta
The following table compares the features and capabilities of HTTP/2 with HTTP/3:
An overview of HTTP/2
HTTP/2 is an extension of HTTP/1.1, not a replacement for it. The application semantics remain the same, with the same HTTP methods, status codes, URIs, and header fields.
Every HTTP/2 connection starts as HTTP/1.1 and the connection upgrades if the client supports HTTP/2. HTTP/2 uses a single TCP connection between the client and the server, which remains open for the duration of the interaction.

[P5] (from Use HTTP/3 with the ASP.NET Core Kestrel web server)
The key differences from HTTP/2 to HTTP/3 are:
- Transport Protocol: HTTP/3 uses QUIC instead of TCP. QUIC offers improved performance, lower latency, and better reliability, especially on mobile and lossy networks.
- Head-of-Line Blocking: HTTP/2 can suffer from head-of-line blocking at the TCP level, where a delay in one stream can affect others. HTTP/3, with QUIC, provides independent streams, so packet loss in one stream doesn't stall others.
- Connection Establishment: HTTP/3 with QUIC can establish connections faster, as it combines transport and encryption handshakes.
- Encryption: HTTP/3 mandates TLS 1.3 encryption, providing enhanced security by default, whereas it's optional in HTTP/2.
- Multiplexing: While both support multiplexing, HTTP/3's implementation with QUIC is more efficient and avoids the TCP-level head-of-line blocking issues.

[P6] (from What Is HTTP/3? Key Features, Benefits - Fastly | Fastly)
In many real-world scenarios, HTTP/3 can reduce latency and page load times, particularly when network conditions are less than ideal. Because QUIC handles packet loss more efficiently and establishes connections more quickly, users may experience faster content delivery and more consistent performance.
HTTP/3 is particularly beneficial in environments where:
- Mobile connectivity is common
- High latency networks are involved
- Packet loss occurs frequently
- Multiple resources are loaded simultaneously
Keep in mind that websites that are already highly optimized may see smaller improvements compared to those operating on more challenging network conditions.
How is HTTP/3 different from HTTP/1.1 and HTTP/2?
The main difference between HTTP/2 and HTTP/3 is the underlying transport protocol. The chart below describes the key differences between HTTP/3 vs. HTTP/2.

[P7] (from What Is HTTP/3? Key Features, Benefits - Fastly | Fastly)
What is HTTP/3?
HTTP/3 is the most current version of the Hypertext Transfer Protocol (HTTP), which is the protocol used to transfer data between web browsers and websites. Protocols are a set of rules or standards that dictate how data or information is transmitted, received, and interpreted between devices, systems, or parties.
HTTP/3 improves how data is delivered across the internet by using a newer transport protocol called QUIC, instead of the traditional TCP used by HTTP/1.1 and HTTP/2. HTTP/3 was designed to make websites more reliable, more secure, and faster to load. This is especially true for networks with high latency or packet loss (like mobile networks).
In simplest terms, HTTP/3 is an update to existing versions of HTTP aimed at providing faster and more secure web experiences.

[P8] (from What Is HTTP/3? Key Features, Benefits - Fastly | Fastly)
Both HTTP/1.1 and HTTP/2 rely on TCP, which was previously the traditional transport protocol for internet traffic. While HTTP/2 introduced major improvements like multiplexing multiple requests over a single connection, it still had some limitations from TCP.
HTTP/3 replaces TCP with QUIC, a modern transport protocol designed to improve performance. Because QUIC handles many features like encryption, congestion control, and connection management directly at the transport layer, HTTP/3 can reduce delays and recover more efficiently from network disruptions.
Do browsers support HTTP/3?
Yes. Most modern browsers now support HTTP/3 and can automatically use it when it is available.
Major browsers that support HTTP/3 include:
- Google Chrome
- Microsoft Edge
- Mozilla Firefox
- Apple Safari
Browsers use a mechanism called protocol negotiation to determine the best supported protocol between the client and server. If HTTP/3 is available, the browser will typically use it automatically. If not, it will fall back to HTTP/2 or HTTP/1.1, all without the person browsing being aware of this activity occurring behind the browser.

````

## Errors and warnings

(none)

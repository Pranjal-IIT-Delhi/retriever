# cmp-http3

**Question:** What are the main differences between HTTP/2 and HTTP/3?

Category: compare · as_of: - · mode rounds, budget standard
The system assumes you cache the prompt and schema where you host the model. Tokens: 1803 of question material; fixed apart, not in that count: system prompt 552 + schema 1782 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)).
Model requests stopped before sending: 1. Seconds: 17.7.

## Queries

1. What are the main differences between HTTP/2 and HTTP/3?
2. main differences between HTTP/2 HTTP/3

## Search calls

| provider | query | outcome | results | seconds | error |
|---|---|---|---|---|---|
| tavily | What are the main differences between HTTP/2 and HTTP/3? | HTTPStatusError |  | 0.578 | Client error '432 ' for url 'https://api.tavily.com/search' For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432 |
| tavily | main differences between HTTP/2 HTTP/3 | HTTPStatusError |  | 0.578 | Client error '432 ' for url 'https://api.tavily.com/search' For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432 |
| exa | What are the main differences between HTTP/2 and HTTP/3? | results | 6 | 0.938 |  |
| exa | main differences between HTTP/2 HTTP/3 | results | 6 | 1.359 |  |
| jina | What are the main differences between HTTP/2 and HTTP/3? | results | 6 | 2.016 |  |
| jina | main differences between HTTP/2 HTTP/3 | results | 6 | 2.328 |  |
| wikipedia | What are the main differences between HTTP/2 and HTTP/3? | results | 6 | 5.109 |  |
| wikipedia | main differences between HTTP/2 HTTP/3 | results | 6 | 11.234 |  |

Retries after rate limits: 0.

## Pages picked

| rank | verdict | site | title | note | url |
|---|---|---|---|---|---|
| 1 | read | logicmonitor.com | HTTP/2 vs. HTTP/3 |  | https://www.logicmonitor.com/deep-dive/http3-vs-http2/introduction |
| 2 | read | ably.com | HTTP/2 vs HTTP/3: A look at key differences and similarities |  | https://ably.com/topic/http-2-vs-http-3 |
| 3 | read | http3-explained.haxx.se | Comparison with HTTP/2 \| HTTP/3 explained |  | https://http3-explained.haxx.se/en/h3/h3-h2 |
| 4 | read | blog.cloudflare.com | Comparing HTTP/3 vs. HTTP/2 Performance |  | https://blog.cloudflare.com/http-3-vs-http-2 |
| 5 | read | litespeedtech.com | HTTP/3 Frequently Asked Questions - LiteSpeed Technologies |  | https://litespeedtech.com/http3-faq |
| 6 | read | en.wikipedia.org | HTTP/2 |  | https://en.wikipedia.org/wiki/HTTP/2 |
| 7 | read | learn.microsoft.com | Use HTTP/3 with the ASP.NET Core Kestrel web server |  | https://learn.microsoft.com/en-us/aspnet/core/fundamentals/servers/kestrel/http3?view=aspnetcore-9.0 |

## Search results not picked

(none)

## Passages selected

Finding: error APIStatusError: Error code: 418 - round input dump: not sent to a model

### P1: Comparison with HTTP/2 \| HTTP/3 explained (251 words)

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

### P2: HTTP/2 - Wikipedia (137 words)

https://en.wikipedia.org/wiki/HTTP/2  

````text
HTTP/2 (originally named HTTP/2.0) is a major revision of the HTTP network protocol used by the World Wide Web. It was derived from the earlier experimental SPDY protocol, originally developed by Google.[1][2] HTTP/2 was developed by the HTTP Working Group (also called httpbis, where "bis" means "twice" in Latin) of the Internet Engineering Task Force (IETF).[3][4][5] HTTP/2 was the first new version of HTTP since HTTP/1.1, which was standardized in RFC 2068 in 1997. The Working Group presented HTTP/2 to the Internet Engineering Steering Group (IESG) for consideration as a Proposed Standard in December 2014,[6][7] and IESG approved it to publish as Proposed Standard on February 17, 2015 (and was updated in February 2020 in regard to TLS 1.3 and again in June 2022). The initial HTTP/2 specification was published as RFC 7540 on May 14, 2015.[8]
````

### P3: HTTP/2 vs HTTP/3: A look at key differences and similarities (140 words)

https://ably.com/topic/http-2-vs-http-3  

````text
In terms of syntax and semantic structure, HTTP/3 is similar to HTTP/2. HTTP/3 engages in the same kinds of request/response message exchanges, with a data format that contains methods, headers, status codes, and body. However, a significant difference HTTP/3 introduces is in the stacking order of protocol layers on top of UDP, as shown in the following diagram.

Source: Kinsta
The following table compares the features and capabilities of HTTP/2 with HTTP/3:


An overview of HTTP/2
HTTP/2 is an extension of HTTP/1.1, not a replacement for it. The application semantics remain the same, with the same HTTP methods, status codes, URIs, and header fields.
Every HTTP/2 connection starts as HTTP/1.1 and the connection upgrades if the client supports HTTP/2. HTTP/2 uses a single TCP connection between the client and the server, which remains open for the duration of the interaction.
````

### P4: HTTP/2 vs. HTTP/3 (123 words)

https://www.logicmonitor.com/deep-dive/http3-vs-http2/introduction  

````text
The rest of this article explores these differences in detail.
Protocol
The main distinction between HTTP/2 and HTTP/3 lies in their underlying transport protocols, TCP and QUIC. HTTP/2 over TCP, the backbone of Internet communication for decades, offers reliable, ordered delivery of a byte stream between applications. However, it has particular challenges.
HTTP/2 TCP limitations
Most TCP flavors implemented nowadays ensure data integrity by requiring that packets be processed in order. In any case, independent of the TCP flavor, the application layer won’t be able to read the results being transmitted until they are received in sequence. If a packet is lost, subsequent packets must wait until the missing packet is retransmitted and received. This causes delays and head-of-line blocking in multiplexed connections.
````

### P5: HTTP/3 and QUIC FAQ (135 words)

https://litespeedtech.com/http3-faq  

````text
- What are HTTP/3 and QUIC?
  - HTTP/3 is the newest version of the Hypertext Transfer Protocol, formerly referred to as "HTTP over QUIC," and is the successor to HTTP/2. QUIC was originally a Google effort to improve HTTP/2 by transporting it encrypted over UDP. In 2016, the IETF began working to standardize the protocol. Part of that process involved splitting QUIC into the transport protocol (QUIC) and the application protocol (HTTP/3). HTTP/3 is close to its final form. The IETF drafts are going through the last formalities before being published as RFCs.
- What is the difference between HTTP/3 and HTTP/2?
  - The main difference is HTTP/3 uses QUIC, which is is built on UDP, while HTTP/2 uses TCP. In addition, HTTP/3 uses QPACK to compress headers, while HTTP/2 uses HPACK to compress headers.
````

### P6: Use HTTP/3 with the ASP.NET Core Kestrel web server (123 words)

https://learn.microsoft.com/en-us/aspnet/core/fundamentals/servers/kestrel/http3?view=aspnetcore-9.0  

````text
The key differences from HTTP/2 to HTTP/3 are:
- Transport Protocol: HTTP/3 uses QUIC instead of TCP. QUIC offers improved performance, lower latency, and better reliability, especially on mobile and lossy networks.
- Head-of-Line Blocking: HTTP/2 can suffer from head-of-line blocking at the TCP level, where a delay in one stream can affect others. HTTP/3, with QUIC, provides independent streams, so packet loss in one stream doesn't stall others.
- Connection Establishment: HTTP/3 with QUIC can establish connections faster, as it combines transport and encryption handshakes.
- Encryption: HTTP/3 mandates TLS 1.3 encryption, providing enhanced security by default, whereas it's optional in HTTP/2.
- Multiplexing: While both support multiplexing, HTTP/3's implementation with QUIC is more efficient and avoids the TCP-level head-of-line blocking issues.
````

### P7: HTTP/2 vs HTTP/3: A look at key differences and similarities (131 words)

https://ably.com/topic/http-2-vs-http-3  

````text
That pesky Head of Line Blocking again
HTTP/2 addressed HTTP-level head-of-line blocking problem by allowing resources to be sent multiplexed, broken up into chunks simultaneously over the same connection. However, TCP-level head-of-the line blocking can still occur as packets get lost and have to get resent in the correct order all over again.
How is HTTP/2 different from HTTP/3?
The aim of HTTP/3 is to provide fast, reliable, and secure web connections across all forms of devices by resolving transport-related issues of HTTP/2. To do this, it uses a different transport layer network protocol called QUIC, originally developed by Google.
The fundamental difference between HTTP/2 and HTTP/3 is that HTTP/3 runs over QUIC, and QUIC runs over connectionless UDP instead of the connection-oriented TCP (used by all previous versions of HTTP).
````

### P8: Comparing HTTP/3 vs. HTTP/2 Performance (116 words)

https://blog.cloudflare.com/http-3-vs-http-2  

````text
Comparing HTTP/3 vs. HTTP/2 Performance

We announced support for HTTP/3, the successor to HTTP/2 during Cloudflare’s birthday week last year. Our goal is and has always been to help build a better Internet. Collaborating on standards is a big part of that, and we're very fortunate to do that here.
Even though HTTP/3 is still in draft status, we've seen a lot of interest from our users. So far, over 113,000 zones have activated HTTP/3 and, if you are using an experimental browser those zones can be accessed using the new protocol! It's been great seeing so many people enable HTTP/3: having real websites accessible through HTTP/3 means browsers have more diverse properties to test against.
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
What are the main differences between HTTP/2 and HTTP/3?

ANSWER SO FAR:
(none yet)

FACTS ALREADY VERIFIED:
(none yet)

PASSAGES:
[P1] (from Comparison with HTTP/2 | HTTP/3 explained)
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

[P2] (from HTTP/2 - Wikipedia)
HTTP/2 (originally named HTTP/2.0) is a major revision of the HTTP network protocol used by the World Wide Web. It was derived from the earlier experimental SPDY protocol, originally developed by Google.[1][2] HTTP/2 was developed by the HTTP Working Group (also called httpbis, where "bis" means "twice" in Latin) of the Internet Engineering Task Force (IETF).[3][4][5] HTTP/2 was the first new version of HTTP since HTTP/1.1, which was standardized in RFC 2068 in 1997. The Working Group presented HTTP/2 to the Internet Engineering Steering Group (IESG) for consideration as a Proposed Standard in December 2014,[6][7] and IESG approved it to publish as Proposed Standard on February 17, 2015 (and was updated in February 2020 in regard to TLS 1.3 and again in June 2022). The initial HTTP/2 specification was published as RFC 7540 on May 14, 2015.[8]

[P3] (from HTTP/2 vs HTTP/3: A look at key differences and similarities)
In terms of syntax and semantic structure, HTTP/3 is similar to HTTP/2. HTTP/3 engages in the same kinds of request/response message exchanges, with a data format that contains methods, headers, status codes, and body. However, a significant difference HTTP/3 introduces is in the stacking order of protocol layers on top of UDP, as shown in the following diagram.

Source: Kinsta
The following table compares the features and capabilities of HTTP/2 with HTTP/3:


An overview of HTTP/2
HTTP/2 is an extension of HTTP/1.1, not a replacement for it. The application semantics remain the same, with the same HTTP methods, status codes, URIs, and header fields.
Every HTTP/2 connection starts as HTTP/1.1 and the connection upgrades if the client supports HTTP/2. HTTP/2 uses a single TCP connection between the client and the server, which remains open for the duration of the interaction.

[P4] (from HTTP/2 vs. HTTP/3)
The rest of this article explores these differences in detail.
Protocol
The main distinction between HTTP/2 and HTTP/3 lies in their underlying transport protocols, TCP and QUIC. HTTP/2 over TCP, the backbone of Internet communication for decades, offers reliable, ordered delivery of a byte stream between applications. However, it has particular challenges.
HTTP/2 TCP limitations
Most TCP flavors implemented nowadays ensure data integrity by requiring that packets be processed in order. In any case, independent of the TCP flavor, the application layer won’t be able to read the results being transmitted until they are received in sequence. If a packet is lost, subsequent packets must wait until the missing packet is retransmitted and received. This causes delays and head-of-line blocking in multiplexed connections.

[P5] (from HTTP/3 and QUIC FAQ)
- What are HTTP/3 and QUIC?
  - HTTP/3 is the newest version of the Hypertext Transfer Protocol, formerly referred to as "HTTP over QUIC," and is the successor to HTTP/2. QUIC was originally a Google effort to improve HTTP/2 by transporting it encrypted over UDP. In 2016, the IETF began working to standardize the protocol. Part of that process involved splitting QUIC into the transport protocol (QUIC) and the application protocol (HTTP/3). HTTP/3 is close to its final form. The IETF drafts are going through the last formalities before being published as RFCs.
- What is the difference between HTTP/3 and HTTP/2?
  - The main difference is HTTP/3 uses QUIC, which is is built on UDP, while HTTP/2 uses TCP. In addition, HTTP/3 uses QPACK to compress headers, while HTTP/2 uses HPACK to compress headers.

[P6] (from Use HTTP/3 with the ASP.NET Core Kestrel web server)
The key differences from HTTP/2 to HTTP/3 are:
- Transport Protocol: HTTP/3 uses QUIC instead of TCP. QUIC offers improved performance, lower latency, and better reliability, especially on mobile and lossy networks.
- Head-of-Line Blocking: HTTP/2 can suffer from head-of-line blocking at the TCP level, where a delay in one stream can affect others. HTTP/3, with QUIC, provides independent streams, so packet loss in one stream doesn't stall others.
- Connection Establishment: HTTP/3 with QUIC can establish connections faster, as it combines transport and encryption handshakes.
- Encryption: HTTP/3 mandates TLS 1.3 encryption, providing enhanced security by default, whereas it's optional in HTTP/2.
- Multiplexing: While both support multiplexing, HTTP/3's implementation with QUIC is more efficient and avoids the TCP-level head-of-line blocking issues.

[P7] (from HTTP/2 vs HTTP/3: A look at key differences and similarities)
That pesky Head of Line Blocking again
HTTP/2 addressed HTTP-level head-of-line blocking problem by allowing resources to be sent multiplexed, broken up into chunks simultaneously over the same connection. However, TCP-level head-of-the line blocking can still occur as packets get lost and have to get resent in the correct order all over again.
How is HTTP/2 different from HTTP/3?
The aim of HTTP/3 is to provide fast, reliable, and secure web connections across all forms of devices by resolving transport-related issues of HTTP/2. To do this, it uses a different transport layer network protocol called QUIC, originally developed by Google.
The fundamental difference between HTTP/2 and HTTP/3 is that HTTP/3 runs over QUIC, and QUIC runs over connectionless UDP instead of the connection-oriented TCP (used by all previous versions of HTTP).

[P8] (from Comparing HTTP/3 vs. HTTP/2 Performance)
Comparing HTTP/3 vs. HTTP/2 Performance

We announced support for HTTP/3, the successor to HTTP/2 during Cloudflare’s birthday week last year. Our goal is and has always been to help build a better Internet. Collaborating on standards is a big part of that, and we're very fortunate to do that here.
Even though HTTP/3 is still in draft status, we've seen a lot of interest from our users. So far, over 113,000 zones have activated HTTP/3 and, if you are using an experimental browser those zones can be accessed using the new protocol! It's been great seeing so many people enable HTTP/3: having real websites accessible through HTTP/3 means browsers have more diverse properties to test against.

````

## Errors and warnings

- search tavily (What are the main differences between HTTP/2 and HTTP/3?): HTTPStatusError Client error '432 ' for url 'https://api.tavily.com/search'
For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432
- search tavily (main differences between HTTP/2 HTTP/3): HTTPStatusError Client error '432 ' for url 'https://api.tavily.com/search'
For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432

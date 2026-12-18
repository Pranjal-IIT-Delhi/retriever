# cmp-sqlite-pg

**Question:** SQLite vs PostgreSQL: which suits a small single-user desktop app, and why?

Category: compare · as_of: - · mode rounds, budget standard
The system assumes you cache the prompt and schema where you host the model. Tokens: 1627 of question material; fixed apart, not in that count: system prompt 552 + schema 1782 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)).
Model requests stopped before sending: 1. Seconds: 24.4.

## Queries

1. SQLite vs PostgreSQL: which suits a small single-user desktop app, and why?
2. SQLite vs PostgreSQL suits small single-user desktop app

## Search calls

| provider | query | outcome | results | seconds | error |
|---|---|---|---|---|---|
| tavily | SQLite vs PostgreSQL: which suits a small single-user desktop app, and why? | HTTPStatusError |  | 0.578 | Client error '432 ' for url 'https://api.tavily.com/search' For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432 |
| tavily | SQLite vs PostgreSQL suits small single-user desktop app | HTTPStatusError |  | 0.578 | Client error '432 ' for url 'https://api.tavily.com/search' For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432 |
| exa | SQLite vs PostgreSQL suits small single-user desktop app | results | 6 | 1.031 |  |
| exa | SQLite vs PostgreSQL: which suits a small single-user desktop app, and why? | results | 6 | 1.172 |  |
| jina | SQLite vs PostgreSQL: which suits a small single-user desktop app, and why? | results | 6 | 3.531 |  |
| jina | SQLite vs PostgreSQL suits small single-user desktop app | results | 6 | 4.422 |  |
| wikipedia | SQLite vs PostgreSQL: which suits a small single-user desktop app, and why? | empty | 0 | 5.453 |  |
| wikipedia | SQLite vs PostgreSQL suits small single-user desktop app | empty | 0 | 11.438 |  |

Retries after rate limits: 0.

## Pages picked

| rank | verdict | site | title | note | url |
|---|---|---|---|---|---|
| 1 | read | cstsolution.com | SQLite vs Postgres for a Small App, Measured |  | https://cstsolution.com/blog/sqlite-or-postgres/ |
| 2 | read | lockmargin.com | Why I Chose SQLite Over PostgreSQL \| LockMargin |  | https://lockmargin.com/blog/why-i-chose-sqlite-over-postgresql.html |
| 3 | read | tinybird.co | Postgres vs SQLite |  | https://www.tinybird.co/blog/postgres-vs-sqlite |
| 4 | not needed | reddit.com | Very small web server: SQLite or PostgreSQL? : r/django | trying the Jina Reader | https://www.reddit.com/r/django/comments/1ivvs5k/very_small_web_server_sqlite_or_postgresql/ |
| 5 | read | myt00ls.com | SQLite vs PostgreSQL for small business software - myt00ls.com |  (via search provider's copy) | https://myt00ls.com/guides/sqlite-vs-postgresql/ |
| 6 | short | reddit.com | Should I Go with SQLite or PostgreSQL? : r/django | too short (0 characters) | https://www.reddit.com/r/django/comments/190stmw/should_i_go_with_sqlite_or_postgresql/ |
| 7 | read | martinchammah.dev | SQLite vs Postgres: Which Is Best for You? \| Martin Chammah |  | https://martinchammah.dev/blog/sqlite-vs-postgres-which-is-best-for-you |
| 8 | read | sqlite.org | Appropriate Uses For SQLite |  | https://sqlite.org/whentouse.html |

## Search results not picked

(none)

## Passages selected

Finding: error APIStatusError: Error code: 418 - round input dump: not sent to a model

### P1: Why I Chose SQLite Over PostgreSQL \| LockMargin (126 words)

https://lockmargin.com/blog/why-i-chose-sqlite-over-postgresql.html  

````text
Why I Chose SQLite Over PostgreSQL
Quick Answer
I chose SQLite over PostgreSQL because LockMargin is a desktop app that runs on the user's machine — not on a server. SQLite is embedded, zero-config, single-file, and requires no administration. PostgreSQL is a server database. For a freelancer who just wants to send an invoice, asking them to install PostgreSQL isn't a product. It's a sysadmin job.
The Decision Point
December 2025. I had the basic app working — create a client, generate an invoice, export to PDF. But I needed a database. Two options:
- SQLite — embedded, single-file, zero-config
- PostgreSQL — server-based, multi-user, enterprise-grade
I'd spent 20 years building systems with PostgreSQL. I knew it. I loved it. But I chose SQLite. Here's why.
````

### P2: SQLite or Postgres for a small app? (158 words)

https://cstsolution.com/blog/sqlite-or-postgres/  

````text
SQLite or Postgres for a small app?
With one writer, SQLite in WAL mode out-committed Postgres 16 on our laptop. A second writer took its worst commit from 1.1 ms to 237 ms.

In SQLite vs Postgres for a small app, SQLite's limit is the worst-case commit, not throughput: going from one writer process to two took SQLite's slowest commit from 1.1 ms to 237 ms, and at eight writers it reached 1,702 ms against Postgres 16's 11.2 ms. With a single writer, SQLite in WAL mode out-committed Postgres by about 1.6x to 3.7x depending on the harness, and out-read it about 20x on point lookups.
Two pieces of folklore fight over this. "SQLite is a toy, use a real database" is wrong for a one-writer app. "SQLite is all you need" is wrong as soon as a second process writes, and wrong in a way no throughput graph shows: only the 99.9th percentile, and only in production.
````

### P3: SQLite vs Postgres: Which Is Best for You? \| Martin Chammah (126 words)

https://martinchammah.dev/blog/sqlite-vs-postgres-which-is-best-for-you  
Context: Sequential writes (single connection)

````text
- Postgres is a little slower due to server overhead and durability, but stable.
When it suits you: If your app writes one thing at a time (e.g. desktop app, CLI, offline jobs), SQLite works great for you.
Write concurrency (multiple writers)
- Postgres wins comfortable. With 10 writers in parallel, it maintains good throughput and reasonable latencies.
- SQLite handles many reads well, but with many simultaneous writes it starts to get stuck due to locks.
When it suits you: if you have concurrent users, APIs with real traffic or multiple processes writing, go with Postgres.
Concurrent reads
- With WAL, SQLite reads in parallel without drama. For “read-heavy” it performs more than it seems.
- Postgres remains consistent and responsive, even under mixed load.
````

### P4: SQLite vs PostgreSQL for small business software - myt00ls.com (160 words)

https://myt00ls.com/guides/sqlite-vs-postgresql/  

````text
SQLite vs PostgreSQL for small business software - myt00ls.com

# SQLite vs PostgreSQL for small business software

Published 16 October 2026 Updated 16 October 2026 By myt00ls.com

SQLite and PostgreSQL are both excellent databases, but they solve different operational problems. For a small business application, the deciding factor is often not data size but how many computers need to work on the same live data.

## SQLite: a database inside one file

SQLite runs inside the application process and stores the database in a local file. There is no separate database server to install, configure or monitor. That makes deployment extremely simple: the application opens the database file and performs SQL operations directly.

For a single-user desktop program, this is hard to beat. Backups can be straightforward, latency is very low, and there are few moving parts. DBRepairs uses this model in its desktop edition so a repair shop can install the application and start working without maintaining server infrastructure.
````

### P5: Why I Chose SQLite Over PostgreSQL \| LockMargin (117 words)

https://lockmargin.com/blog/why-i-chose-sqlite-over-postgresql.html  

````text
The Conversation
I was leaning toward PostgreSQL. It's what I know. It's what I've used for factories, retail chains, service companies. It handles concurrency, transactions, complex queries. Why would I downgrade to SQLite?
Because you're not building a factory system anymore. You're building a desktop app for one person. PostgreSQL is a server. Where's the server going to run?
On the user's machine?
Then you're asking freelancers to install PostgreSQL, configure it, manage backups, handle updates. That's not a product. That's a sysadmin job. I wouldn't install it myself, and I'm a backend engineer. Imagine an accountant from Zhytomyr who last saw a command line in 2009.
Fair point. But SQLite — isn't it just for prototypes?
````

### P6: Postgres vs SQLite (140 words)

https://www.tinybird.co/blog/postgres-vs-sqlite  

````text
Postgres and SQLite both speak SQL. Both support transactions, indexes, and standard relational data modeling. But they are designed for fundamentally different environments, and comparing them is less like choosing between two competitors and more like choosing between a local file system and a network file server. The use cases don't overlap as much as developers expect.
This post covers the genuine trade-offs, where SQLite outperforms the expectation, where Postgres is the only appropriate choice, and what happens when either database is asked to do analytical work at scale.
The architectural difference
SQLite is a C library embedded directly in your application process. There is no server, no network protocol, no authentication layer, and no concurrent write access from multiple processes. The database is a single file on disk. Your application reads and writes it directly through the SQLite library.
````

### P7: SQLite vs Postgres: Which Is Best for You? \| Martin Chammah (122 words)

https://martinchammah.dev/blog/sqlite-vs-postgres-which-is-best-for-you  

````text
Game-changing features
- Postgres: extensions (PostGIS, pgvector), Row Level Security, advanced types, partial indexes, replication, partitioning, powerful triggers.
- SQLite: FTS5 (full-text search) and JSON1 go a long way, but not at the same level as Postgres. For edge/embedded, it's a great goal.
I chose wisely (without marrying anyone)
I chose SQLite if:
- Your app is single-user or with few concurrent writes.
- You want zero-admin and portability (one file and bye).
- You're on edge, CLI, desktop, prototyping, or lightweight microservices.
- You are looking for very low costs and extreme simplicity.
I chose Postgres if:
- You have real traffic with multiple clients writing at the same time.
- You are going to make complex queries, reports or analytics.
````

### P8: SQLite vs Postgres: Which Is Best for You? \| Martin Chammah (124 words)

https://martinchammah.dev/blog/sqlite-vs-postgres-which-is-best-for-you  

````text
When it suits you: Both work well, but if you also need to write a lot at the same time, Postgres is still stronger.
Complex queries and planner
- Postgres breaks it with large joins, CTEs, more mature scheduler, types, extensions, etc.
- SQLite compliant, but designed for simplicity. In heavy queries the difference is noticeable.
When it suits you: if you are going to do reporting, analytics, complex filters, advanced searches... Postgres.
Operation, backups and mental cost
- SQLite is a file. Zero admin, backup with copy the file or VACUUM INTO, and that's it. Ideal for quick and cheap deployment.
- Postgres requires service, users, roles, backups with pg_dump/pg_basebackup, autovacuum, pooling (pgbouncer) if there are many connections, etc. More work, more power.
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
SQLite vs PostgreSQL: which suits a small single-user desktop app, and why?

ANSWER SO FAR:
(none yet)

FACTS ALREADY VERIFIED:
(none yet)

PASSAGES:
[P1] (from Why I Chose SQLite Over PostgreSQL | LockMargin)
Why I Chose SQLite Over PostgreSQL
Quick Answer
I chose SQLite over PostgreSQL because LockMargin is a desktop app that runs on the user's machine — not on a server. SQLite is embedded, zero-config, single-file, and requires no administration. PostgreSQL is a server database. For a freelancer who just wants to send an invoice, asking them to install PostgreSQL isn't a product. It's a sysadmin job.
The Decision Point
December 2025. I had the basic app working — create a client, generate an invoice, export to PDF. But I needed a database. Two options:
- SQLite — embedded, single-file, zero-config
- PostgreSQL — server-based, multi-user, enterprise-grade
I'd spent 20 years building systems with PostgreSQL. I knew it. I loved it. But I chose SQLite. Here's why.

[P2] (from SQLite or Postgres for a small app?)
SQLite or Postgres for a small app?
With one writer, SQLite in WAL mode out-committed Postgres 16 on our laptop. A second writer took its worst commit from 1.1 ms to 237 ms.

In SQLite vs Postgres for a small app, SQLite's limit is the worst-case commit, not throughput: going from one writer process to two took SQLite's slowest commit from 1.1 ms to 237 ms, and at eight writers it reached 1,702 ms against Postgres 16's 11.2 ms. With a single writer, SQLite in WAL mode out-committed Postgres by about 1.6x to 3.7x depending on the harness, and out-read it about 20x on point lookups.
Two pieces of folklore fight over this. "SQLite is a toy, use a real database" is wrong for a one-writer app. "SQLite is all you need" is wrong as soon as a second process writes, and wrong in a way no throughput graph shows: only the 99.9th percentile, and only in production.

[P3] (from SQLite vs Postgres: Which Is Best for You? | Martin Chammah; Sequential writes (single connection))
- Postgres is a little slower due to server overhead and durability, but stable.
When it suits you: If your app writes one thing at a time (e.g. desktop app, CLI, offline jobs), SQLite works great for you.
Write concurrency (multiple writers)
- Postgres wins comfortable. With 10 writers in parallel, it maintains good throughput and reasonable latencies.
- SQLite handles many reads well, but with many simultaneous writes it starts to get stuck due to locks.
When it suits you: if you have concurrent users, APIs with real traffic or multiple processes writing, go with Postgres.
Concurrent reads
- With WAL, SQLite reads in parallel without drama. For “read-heavy” it performs more than it seems.
- Postgres remains consistent and responsive, even under mixed load.

[P4] (from SQLite vs PostgreSQL for small business software - myt00ls.com)
SQLite vs PostgreSQL for small business software - myt00ls.com

# SQLite vs PostgreSQL for small business software

Published 16 October 2026 Updated 16 October 2026 By myt00ls.com

SQLite and PostgreSQL are both excellent databases, but they solve different operational problems. For a small business application, the deciding factor is often not data size but how many computers need to work on the same live data.

## SQLite: a database inside one file

SQLite runs inside the application process and stores the database in a local file. There is no separate database server to install, configure or monitor. That makes deployment extremely simple: the application opens the database file and performs SQL operations directly.

For a single-user desktop program, this is hard to beat. Backups can be straightforward, latency is very low, and there are few moving parts. DBRepairs uses this model in its desktop edition so a repair shop can install the application and start working without maintaining server infrastructure.

[P5] (from Why I Chose SQLite Over PostgreSQL | LockMargin)
The Conversation
I was leaning toward PostgreSQL. It's what I know. It's what I've used for factories, retail chains, service companies. It handles concurrency, transactions, complex queries. Why would I downgrade to SQLite?
Because you're not building a factory system anymore. You're building a desktop app for one person. PostgreSQL is a server. Where's the server going to run?
On the user's machine?
Then you're asking freelancers to install PostgreSQL, configure it, manage backups, handle updates. That's not a product. That's a sysadmin job. I wouldn't install it myself, and I'm a backend engineer. Imagine an accountant from Zhytomyr who last saw a command line in 2009.
Fair point. But SQLite — isn't it just for prototypes?

[P6] (from Postgres vs SQLite)
Postgres and SQLite both speak SQL. Both support transactions, indexes, and standard relational data modeling. But they are designed for fundamentally different environments, and comparing them is less like choosing between two competitors and more like choosing between a local file system and a network file server. The use cases don't overlap as much as developers expect.
This post covers the genuine trade-offs, where SQLite outperforms the expectation, where Postgres is the only appropriate choice, and what happens when either database is asked to do analytical work at scale.
The architectural difference
SQLite is a C library embedded directly in your application process. There is no server, no network protocol, no authentication layer, and no concurrent write access from multiple processes. The database is a single file on disk. Your application reads and writes it directly through the SQLite library.

[P7] (from SQLite vs Postgres: Which Is Best for You? | Martin Chammah)
Game-changing features
- Postgres: extensions (PostGIS, pgvector), Row Level Security, advanced types, partial indexes, replication, partitioning, powerful triggers.
- SQLite: FTS5 (full-text search) and JSON1 go a long way, but not at the same level as Postgres. For edge/embedded, it's a great goal.
I chose wisely (without marrying anyone)
I chose SQLite if:
- Your app is single-user or with few concurrent writes.
- You want zero-admin and portability (one file and bye).
- You're on edge, CLI, desktop, prototyping, or lightweight microservices.
- You are looking for very low costs and extreme simplicity.
I chose Postgres if:
- You have real traffic with multiple clients writing at the same time.
- You are going to make complex queries, reports or analytics.

[P8] (from SQLite vs Postgres: Which Is Best for You? | Martin Chammah)
When it suits you: Both work well, but if you also need to write a lot at the same time, Postgres is still stronger.
Complex queries and planner
- Postgres breaks it with large joins, CTEs, more mature scheduler, types, extensions, etc.
- SQLite compliant, but designed for simplicity. In heavy queries the difference is noticeable.
When it suits you: if you are going to do reporting, analytics, complex filters, advanced searches... Postgres.
Operation, backups and mental cost
- SQLite is a file. Zero admin, backup with copy the file or VACUUM INTO, and that's it. Ideal for quick and cheap deployment.
- Postgres requires service, users, roles, backups with pg_dump/pg_basebackup, autovacuum, pooling (pgbouncer) if there are many connections, etc. More work, more power.

````

## Errors and warnings

- search tavily (SQLite vs PostgreSQL: which suits a small single-user deskto): HTTPStatusError Client error '432 ' for url 'https://api.tavily.com/search'
For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432
- search tavily (SQLite vs PostgreSQL suits small single-user desktop app): HTTPStatusError Client error '432 ' for url 'https://api.tavily.com/search'
For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/432

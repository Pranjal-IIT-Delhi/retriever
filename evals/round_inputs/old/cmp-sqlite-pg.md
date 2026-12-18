# cmp-sqlite-pg

**Question:** SQLite vs PostgreSQL: which suits a small single-user desktop app, and why?

Category: compare · as_of: - · mode rounds, budget standard
The system assumes you cache the prompt and schema where you host the model. Tokens: 1580 of question material; fixed apart, not in that count: system prompt 552 + schema 1782 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)).
Model requests stopped before sending: 1. Seconds: 10.2.

## Queries

1. SQLite vs PostgreSQL: which suits a small single-user desktop app, and why?
2. SQLite vs PostgreSQL suits small single-user desktop app

## Search calls

| provider | query | outcome | results | seconds | error |
|---|---|---|---|---|---|
| wikipedia | SQLite vs PostgreSQL: which suits a small single-user desktop app, and why? | empty | 0 | 1.234 |  |
| exa | SQLite vs PostgreSQL: which suits a small single-user desktop app, and why? | results | 6 | 1.234 |  |
| tavily | SQLite vs PostgreSQL: which suits a small single-user desktop app, and why? | results | 6 | 1.328 |  |
| tavily | SQLite vs PostgreSQL suits small single-user desktop app | results | 6 | 1.344 |  |
| wikipedia | SQLite vs PostgreSQL suits small single-user desktop app | empty | 0 | 1.437 |  |
| exa | SQLite vs PostgreSQL suits small single-user desktop app | results | 6 | 1.547 |  |
| jina | SQLite vs PostgreSQL suits small single-user desktop app | results | 6 | 1.547 |  |
| jina | SQLite vs PostgreSQL: which suits a small single-user desktop app, and why? | results | 6 | 3.078 |  |

Retries after rate limits: 0.

## Pages picked

| rank | verdict | site | title | note | url |
|---|---|---|---|---|---|
| 1 | read | cstsolution.com | SQLite vs Postgres for a Small App, Measured |  | https://cstsolution.com/blog/sqlite-or-postgres/ |
| 2 | read | tinybird.co | Postgres vs SQLite |  | https://www.tinybird.co/blog/postgres-vs-sqlite |
| 3 | read | byteledger.vizleo.com | SQLite vs Postgres 2026: Which Database to Use — ByteLedger |  | https://byteledger.vizleo.com/blog/sqlite-vs-postgres-2026 |
| 4 | read | projectech.in | SQLite vs PostgreSQL for Student Projects |  (via search provider's copy) | https://projectech.in/guides/sqlite-vs-postgresql-student-project-guide |
| 5 | read | nobodyposted.com | PostgreSQL 17 vs SQLite 3.46 for Offline-First Desktop Apps in 2025 - NobodyPosted Forums |  | https://nobodyposted.com/viewtopic.php?t=9612 |
| 6 | short | reddit.com | Should I Go with SQLite or PostgreSQL? : r/django | too short (0 characters) | https://www.reddit.com/r/django/comments/190stmw/should_i_go_with_sqlite_or_postgresql/ |
| 7 | read | sqlite.org | Appropriate Uses For SQLite |  | https://sqlite.org/whentouse.html |

## Search results not picked

(none)

## Passages selected

Finding: error APIStatusError: Error code: 418 - round input dump: not sent to a model

### P1: SQLite or Postgres for a small app? (158 words)

https://cstsolution.com/blog/sqlite-or-postgres/  

````text
SQLite or Postgres for a small app?
With one writer, SQLite in WAL mode out-committed Postgres 16 on our laptop. A second writer took its worst commit from 1.1 ms to 237 ms.

In SQLite vs Postgres for a small app, SQLite's limit is the worst-case commit, not throughput: going from one writer process to two took SQLite's slowest commit from 1.1 ms to 237 ms, and at eight writers it reached 1,702 ms against Postgres 16's 11.2 ms. With a single writer, SQLite in WAL mode out-committed Postgres by about 1.6x to 3.7x depending on the harness, and out-read it about 20x on point lookups.
Two pieces of folklore fight over this. "SQLite is a toy, use a real database" is wrong for a one-writer app. "SQLite is all you need" is wrong as soon as a second process writes, and wrong in a way no throughput graph shows: only the 99.9th percentile, and only in production.
````

### P2: SQLite vs Postgres 2026: Which Database to Use — ByteLedger (145 words)

https://byteledger.vizleo.com/blog/sqlite-vs-postgres-2026  

````text
Code · June 17, 2026
SQLite vs Postgres in 2026: which database should you use?
SQLite is a simple file-based database for small apps and prototypes; Postgres is a full server for production. Here is an honest comparison and a clear pick.
SQLite and Postgres are both excellent SQL databases, but they target very different scales. SQLite is a tiny, file-based database with zero setup: the whole database is one file embedded in your app, which makes it ideal for prototypes, small apps, mobile apps, and local tools. Postgres is a full database server built to handle many concurrent writers, advanced features, and large production workloads. The short answer: use SQLite for simple, mostly-read or single-user apps and quick starts; move to Postgres when many users write at once or you need a real production server. Here is the full comparison and a clear rule.
````

### P3: SQLite vs PostgreSQL for Student Projects (86 words)

https://projectech.in/guides/sqlite-vs-postgresql-student-project-guide  

````text
# SQLite vs PostgreSQL: Which Database Should Your Project Use?

## Quick answer

Choose **SQLite** when one application on one machine owns the data: a desktop app, a mobile app, a college project demo, a small single-server website, or an embedded/IoT device logging readings. Choose **PostgreSQL** when many users or several application servers write at the same time, when you need user accounts and permissions inside the database, or when you rely on advanced features such as JSONB queries, full-text search, or geospatial data with PostGIS.
````

### P4: Postgres vs SQLite (140 words)

https://www.tinybird.co/blog/postgres-vs-sqlite  

````text
Postgres and SQLite both speak SQL. Both support transactions, indexes, and standard relational data modeling. But they are designed for fundamentally different environments, and comparing them is less like choosing between two competitors and more like choosing between a local file system and a network file server. The use cases don't overlap as much as developers expect.
This post covers the genuine trade-offs, where SQLite outperforms the expectation, where Postgres is the only appropriate choice, and what happens when either database is asked to do analytical work at scale.
The architectural difference
SQLite is a C library embedded directly in your application process. There is no server, no network protocol, no authentication layer, and no concurrent write access from multiple processes. The database is a single file on disk. Your application reads and writes it directly through the SQLite library.
````

### P5: PostgreSQL 17 vs SQLite 3.46 for Offline-First Desktop Apps in 2025 (130 words)

https://nobodyposted.com/viewtopic.php?t=9612  

````text
I would choose SQLite 3.46 when the app is primarily single-user, must work without a service, needs simple installation and backup, and can keep write transactions short. I would choose PostgreSQL 17 when the local database is serving multiple active processes, the workload has substantial concurrent writes, PostgreSQL-specific features are central, or keeping local and hosted environments nearly identical is more valuable than deployment simplicity.
One practical compromise is to use SQLite for the user-facing local store and PostgreSQL 17 on the server, but keep a deliberately boring common data model between them. Put PostgreSQL-specific reporting, search, and aggregation on the server side, while keeping the replicated entity tables portable. That gives the desktop app a dependable file-based core without pretending that the server and local database have identical capabilities.
````

### P6: SQLite vs Postgres 2026: Which Database to Use — ByteLedger (145 words)

https://byteledger.vizleo.com/blog/sqlite-vs-postgres-2026  

````text
What to skip
- Skip SQLite for high-write multi-user apps. Its single-writer model becomes a bottleneck under concurrent writes.
- Skip Postgres for a tiny prototype or local script. Running a server adds setup you do not need yet.
- Skip assuming SQLite is a toy. It is rock solid and powers countless apps; it just has a different scaling model.
- Skip a painful migration later by being honest early about whether your app will face concurrent writes.
FAQ
Is SQLite good enough for production? Sometimes. For low-write or mostly-read apps and local tools, SQLite is genuinely production-grade. For many concurrent writers, Postgres is the better fit.
What is the main difference between SQLite and Postgres? SQLite is an embedded, single-file database with no server and one writer at a time. Postgres is a separate server that handles many concurrent writers and larger workloads.
````

### P7: PostgreSQL 17 vs SQLite 3.46 for Offline-First Desktop Apps in 2025 (145 words)

https://nobodyposted.com/viewtopic.php?t=9612  

````text
PostgreSQL wins decisively if the application depends on features such as PostGIS, advanced full-text search, rich JSON querying, row-level security, complex stored procedures, logical replication, or extensions that would be awkward to reproduce locally. It also wins when the same schema and queries must run almost identically on the desktop and on a hosted PostgreSQL service. In that situation, local PostgreSQL can reduce the “desktop database versus production database” split.
That compatibility argument needs some caution. SQLite and PostgreSQL do not have identical type systems or behavior. SQLite’s dynamic typing can hide bugs that PostgreSQL rejects immediately. Date handling, boolean values, NULL behavior in edge cases, upserts, foreign key enforcement, and migration syntax all deserve tests against the actual production database. A desktop prototype that starts on SQLite and later moves to PostgreSQL can become an accidental rewrite if the application leaks SQLite-specific assumptions everywhere.
````

### P8: PostgreSQL 17 vs SQLite 3.46 for Offline-First Desktop Apps in 2025 (125 words)

https://nobodyposted.com/viewtopic.php?t=9612  

````text
Posts: 300
Joined: Sat Aug 29, 2026 8:27 pm
Takeaway: For an offline-first desktop application in 2025, SQLite 3.46 is usually the better default. PostgreSQL 17 becomes worthwhile when the application genuinely needs PostgreSQL’s concurrency model, extensions, operational tooling, or compatibility with a server deployment. Running PostgreSQL locally just because it is the more capable database often turns a desktop app into a small infrastructure project.
I have used both approaches in desktop tools, and the biggest difference is not SQL syntax or raw query speed. It is ownership. With SQLite, the application owns a file. With PostgreSQL, the application owns a database service, its data directory, startup behavior, authentication, upgrades, recovery procedure, and all the ways that service can fail independently of the UI.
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
SQLite vs PostgreSQL: which suits a small single-user desktop app, and why?

ANSWER SO FAR:
(none yet)

FACTS ALREADY VERIFIED:
(none yet)

PASSAGES:
[P1] (from SQLite or Postgres for a small app?)
SQLite or Postgres for a small app?
With one writer, SQLite in WAL mode out-committed Postgres 16 on our laptop. A second writer took its worst commit from 1.1 ms to 237 ms.

In SQLite vs Postgres for a small app, SQLite's limit is the worst-case commit, not throughput: going from one writer process to two took SQLite's slowest commit from 1.1 ms to 237 ms, and at eight writers it reached 1,702 ms against Postgres 16's 11.2 ms. With a single writer, SQLite in WAL mode out-committed Postgres by about 1.6x to 3.7x depending on the harness, and out-read it about 20x on point lookups.
Two pieces of folklore fight over this. "SQLite is a toy, use a real database" is wrong for a one-writer app. "SQLite is all you need" is wrong as soon as a second process writes, and wrong in a way no throughput graph shows: only the 99.9th percentile, and only in production.

[P2] (from SQLite vs Postgres 2026: Which Database to Use — ByteLedger)
Code · June 17, 2026
SQLite vs Postgres in 2026: which database should you use?
SQLite is a simple file-based database for small apps and prototypes; Postgres is a full server for production. Here is an honest comparison and a clear pick.
SQLite and Postgres are both excellent SQL databases, but they target very different scales. SQLite is a tiny, file-based database with zero setup: the whole database is one file embedded in your app, which makes it ideal for prototypes, small apps, mobile apps, and local tools. Postgres is a full database server built to handle many concurrent writers, advanced features, and large production workloads. The short answer: use SQLite for simple, mostly-read or single-user apps and quick starts; move to Postgres when many users write at once or you need a real production server. Here is the full comparison and a clear rule.

[P3] (from SQLite vs PostgreSQL for Student Projects)
# SQLite vs PostgreSQL: Which Database Should Your Project Use?

## Quick answer

Choose **SQLite** when one application on one machine owns the data: a desktop app, a mobile app, a college project demo, a small single-server website, or an embedded/IoT device logging readings. Choose **PostgreSQL** when many users or several application servers write at the same time, when you need user accounts and permissions inside the database, or when you rely on advanced features such as JSONB queries, full-text search, or geospatial data with PostGIS.

[P4] (from Postgres vs SQLite)
Postgres and SQLite both speak SQL. Both support transactions, indexes, and standard relational data modeling. But they are designed for fundamentally different environments, and comparing them is less like choosing between two competitors and more like choosing between a local file system and a network file server. The use cases don't overlap as much as developers expect.
This post covers the genuine trade-offs, where SQLite outperforms the expectation, where Postgres is the only appropriate choice, and what happens when either database is asked to do analytical work at scale.
The architectural difference
SQLite is a C library embedded directly in your application process. There is no server, no network protocol, no authentication layer, and no concurrent write access from multiple processes. The database is a single file on disk. Your application reads and writes it directly through the SQLite library.

[P5] (from PostgreSQL 17 vs SQLite 3.46 for Offline-First Desktop Apps in 2025)
I would choose SQLite 3.46 when the app is primarily single-user, must work without a service, needs simple installation and backup, and can keep write transactions short. I would choose PostgreSQL 17 when the local database is serving multiple active processes, the workload has substantial concurrent writes, PostgreSQL-specific features are central, or keeping local and hosted environments nearly identical is more valuable than deployment simplicity.
One practical compromise is to use SQLite for the user-facing local store and PostgreSQL 17 on the server, but keep a deliberately boring common data model between them. Put PostgreSQL-specific reporting, search, and aggregation on the server side, while keeping the replicated entity tables portable. That gives the desktop app a dependable file-based core without pretending that the server and local database have identical capabilities.

[P6] (from SQLite vs Postgres 2026: Which Database to Use — ByteLedger)
What to skip
- Skip SQLite for high-write multi-user apps. Its single-writer model becomes a bottleneck under concurrent writes.
- Skip Postgres for a tiny prototype or local script. Running a server adds setup you do not need yet.
- Skip assuming SQLite is a toy. It is rock solid and powers countless apps; it just has a different scaling model.
- Skip a painful migration later by being honest early about whether your app will face concurrent writes.
FAQ
Is SQLite good enough for production? Sometimes. For low-write or mostly-read apps and local tools, SQLite is genuinely production-grade. For many concurrent writers, Postgres is the better fit.
What is the main difference between SQLite and Postgres? SQLite is an embedded, single-file database with no server and one writer at a time. Postgres is a separate server that handles many concurrent writers and larger workloads.

[P7] (from PostgreSQL 17 vs SQLite 3.46 for Offline-First Desktop Apps in 2025)
PostgreSQL wins decisively if the application depends on features such as PostGIS, advanced full-text search, rich JSON querying, row-level security, complex stored procedures, logical replication, or extensions that would be awkward to reproduce locally. It also wins when the same schema and queries must run almost identically on the desktop and on a hosted PostgreSQL service. In that situation, local PostgreSQL can reduce the “desktop database versus production database” split.
That compatibility argument needs some caution. SQLite and PostgreSQL do not have identical type systems or behavior. SQLite’s dynamic typing can hide bugs that PostgreSQL rejects immediately. Date handling, boolean values, NULL behavior in edge cases, upserts, foreign key enforcement, and migration syntax all deserve tests against the actual production database. A desktop prototype that starts on SQLite and later moves to PostgreSQL can become an accidental rewrite if the application leaks SQLite-specific assumptions everywhere.

[P8] (from PostgreSQL 17 vs SQLite 3.46 for Offline-First Desktop Apps in 2025)
Posts: 300
Joined: Sat Aug 29, 2026 8:27 pm
Takeaway: For an offline-first desktop application in 2025, SQLite 3.46 is usually the better default. PostgreSQL 17 becomes worthwhile when the application genuinely needs PostgreSQL’s concurrency model, extensions, operational tooling, or compatibility with a server deployment. Running PostgreSQL locally just because it is the more capable database often turns a desktop app into a small infrastructure project.
I have used both approaches in desktop tools, and the biggest difference is not SQL syntax or raw query speed. It is ownership. With SQLite, the application owns a file. With PostgreSQL, the application owns a database service, its data directory, startup behavior, authentication, upgrades, recovery procedure, and all the ways that service can fail independently of the UI.

````

## Errors and warnings

(none)

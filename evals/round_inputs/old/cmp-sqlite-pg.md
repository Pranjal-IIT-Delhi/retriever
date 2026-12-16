# cmp-sqlite-pg

**Question:** SQLite vs PostgreSQL: which suits a small single-user desktop app, and why?

Category: compare · as_of: - · mode rounds, budget standard
Input tokens: 2149 (system 552, user 1597; tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)). Schema in the request: 1782 tokens.
Model requests stopped before sending: 1. Seconds: 8.6.

## Queries

1. SQLite vs PostgreSQL: which suits a small single-user desktop app, and why?
2. SQLite vs PostgreSQL suits small single-user desktop app

## Search calls

| provider | query | outcome | results | seconds | error |
|---|---|---|---|---|---|
| wikipedia | SQLite vs PostgreSQL: which suits a small single-user desktop app, and why? | empty | 0 | 0.812 |  |
| exa | SQLite vs PostgreSQL: which suits a small single-user desktop app, and why? | results | 6 | 0.875 |  |
| exa | SQLite vs PostgreSQL suits small single-user desktop app | results | 6 | 0.937 |  |
| tavily | SQLite vs PostgreSQL: which suits a small single-user desktop app, and why? | results | 6 | 1.156 |  |
| wikipedia | SQLite vs PostgreSQL suits small single-user desktop app | empty | 0 | 1.265 |  |
| tavily | SQLite vs PostgreSQL suits small single-user desktop app | results | 6 | 4.031 |  |
| jina | SQLite vs PostgreSQL: which suits a small single-user desktop app, and why? | results | 6 | 4.203 |  |
| jina | SQLite vs PostgreSQL suits small single-user desktop app | results | 6 | 4.453 |  |

Retries after rate limits: 0.

## Pages picked

| rank | verdict | site | title | note | url |
|---|---|---|---|---|---|
| 1 | read | cstsolution.com | SQLite vs Postgres for a Small App, Measured |  | https://cstsolution.com/blog/sqlite-or-postgres/ |
| 2 | read | tinybird.co | Postgres vs SQLite |  | https://www.tinybird.co/blog/postgres-vs-sqlite |
| 3 | read | byteledger.vizleo.com | SQLite vs Postgres 2026: Which Database to Use — ByteLedger |  | https://byteledger.vizleo.com/blog/sqlite-vs-postgres-2026 |
| 4 | read | projectech.in | SQLite vs PostgreSQL for Student Projects |  (via search provider's copy) | https://projectech.in/guides/sqlite-vs-postgresql-student-project-guide |
| 5 | read | mako.ai | PostgreSQL vs SQLite in 2026: When to Use Each — Mako |  | https://mako.ai/guides/postgresql-vs-sqlite |
| 6 | not needed | nobodyposted.com | PostgreSQL 17 vs SQLite 3.46 for Offline-First Desktop Apps in 2025 - NobodyPosted Forums |  | https://nobodyposted.com/viewtopic.php?t=9612 |
| 7 | short | reddit.com | Why you should probably be using SQLite : r/programming | too short (0 characters) | https://www.reddit.com/r/programming/comments/17hl2yz/why_you_should_probably_be_using_sqlite/ |
| 8 | not needed | sqlite.org | Appropriate Uses For SQLite |  | https://sqlite.org/whentouse.html |
| 9 | short | reddit.com | Should I Go with SQLite or PostgreSQL? : r/django | too short (0 characters) | https://www.reddit.com/r/django/comments/190stmw/should_i_go_with_sqlite_or_postgresql/ |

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

### P3: PostgreSQL vs SQLite in 2026: When to Use Each (128 words)

https://mako.ai/guides/postgresql-vs-sqlite  

````text
PostgreSQL vs SQLite in 2026: When to Use Each
PostgreSQL and SQLite aren't really competitors. They solve different problems. PostgreSQL is a client-server database for multi-user applications. SQLite is an embedded database that lives inside your application process. But the question "do I need PostgreSQL or is SQLite enough?" comes up constantly, and the answer has shifted over the years.
This comparison uses PostgreSQL 17/18 and SQLite 3.47+ as of early 2026.
The Short Version
SQLite is the right choice when your application has a single writer, doesn't need network access to the database, and the dataset fits comfortably on one machine. PostgreSQL is the right choice for everything else -- multi-user web apps, concurrent writes, complex queries, and anything that needs to scale beyond a single process.
````

### P4: SQLite vs PostgreSQL for Student Projects (86 words)

https://projectech.in/guides/sqlite-vs-postgresql-student-project-guide  

````text
# SQLite vs PostgreSQL: Which Database Should Your Project Use?

## Quick answer

Choose **SQLite** when one application on one machine owns the data: a desktop app, a mobile app, a college project demo, a small single-server website, or an embedded/IoT device logging readings. Choose **PostgreSQL** when many users or several application servers write at the same time, when you need user accounts and permissions inside the database, or when you rely on advanced features such as JSONB queries, full-text search, or geospatial data with PostGIS.
````

### P5: SQLite vs Postgres 2026: Which Database to Use — ByteLedger (145 words)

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

### P6: SQLite vs Postgres 2026: Which Database to Use — ByteLedger (135 words)

https://byteledger.vizleo.com/blog/sqlite-vs-postgres-2026  

````text
Both are free and trusted; they simply fit different stages.
Which should you choose?
- You are prototyping or building a small app. Choose SQLite. Zero setup gets you shipping immediately.
- You have many users writing data at the same time. Choose Postgres; its concurrency handling is the whole point.
- You build a mobile or desktop app with local storage. SQLite is the standard embedded choice.
- You need advanced types, extensions, or full-text search. Postgres offers far more out of the box. See what an SQL query is.
- You expect to grow into production traffic. Start on SQLite if it is simplest, but plan a clean path to Postgres.
- You cannot decide for a new web app. If real users will write concurrently, default to Postgres; otherwise SQLite is plenty.
````

### P7: SQLite vs PostgreSQL for Student Projects (151 words)

https://projectech.in/guides/sqlite-vs-postgresql-student-project-guide  

````text
PostgreSQL has roles, passwords, and fine-grained permissions: you can give the web application a user that can only read and write specific tables, give a reporting tool read-only access, and keep an admin account separate. Combined with TLS connections, this is the model expected when data is shared or sensitive.

## Five project shapes, five answers

1. **Android or desktop app storing its own data** — SQLite. It is the platform-standard choice, works offline, and needs no server. (On Android you would normally use Room on top of SQLite.)
2. **College project demonstrated from one laptop** — SQLite, unless the project is specifically about database administration. Zero setup means the demo starts when your code starts.
3. **IoT data logger on a Raspberry Pi or gateway** — SQLite. One process appending readings, surviving power cuts with WAL mode, and the whole history is one file you can copy off the device.
````

### P8: SQLite vs PostgreSQL for Student Projects (156 words)

https://projectech.in/guides/sqlite-vs-postgresql-student-project-guide  

````text
## How each one actually works

**SQLite** is not a server. It is a C library linked into your application, and the entire database — tables, indexes, everything — lives in one ordinary file. Your code opens that file and runs SQL through the library. There is nothing to install, no port to configure, and no separate process to keep alive. This is why SQLite is inside every Android phone, every browser, and countless desktop applications: it is the default answer when an application needs structured storage for itself.

**PostgreSQL** is a client-server database. A server process owns the data files, and your application connects to it — usually over TCP — authenticates as a database user, and sends queries. The server coordinates many simultaneous connections, enforces permissions, and keeps working even if your application restarts. That separation is exactly what a multi-user web application needs, and exactly the overhead a single-user desktop tool does not.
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

[P3] (from PostgreSQL vs SQLite in 2026: When to Use Each)
PostgreSQL vs SQLite in 2026: When to Use Each
PostgreSQL and SQLite aren't really competitors. They solve different problems. PostgreSQL is a client-server database for multi-user applications. SQLite is an embedded database that lives inside your application process. But the question "do I need PostgreSQL or is SQLite enough?" comes up constantly, and the answer has shifted over the years.
This comparison uses PostgreSQL 17/18 and SQLite 3.47+ as of early 2026.
The Short Version
SQLite is the right choice when your application has a single writer, doesn't need network access to the database, and the dataset fits comfortably on one machine. PostgreSQL is the right choice for everything else -- multi-user web apps, concurrent writes, complex queries, and anything that needs to scale beyond a single process.

[P4] (from SQLite vs PostgreSQL for Student Projects)
# SQLite vs PostgreSQL: Which Database Should Your Project Use?

## Quick answer

Choose **SQLite** when one application on one machine owns the data: a desktop app, a mobile app, a college project demo, a small single-server website, or an embedded/IoT device logging readings. Choose **PostgreSQL** when many users or several application servers write at the same time, when you need user accounts and permissions inside the database, or when you rely on advanced features such as JSONB queries, full-text search, or geospatial data with PostGIS.

[P5] (from SQLite vs Postgres 2026: Which Database to Use — ByteLedger)
What to skip
- Skip SQLite for high-write multi-user apps. Its single-writer model becomes a bottleneck under concurrent writes.
- Skip Postgres for a tiny prototype or local script. Running a server adds setup you do not need yet.
- Skip assuming SQLite is a toy. It is rock solid and powers countless apps; it just has a different scaling model.
- Skip a painful migration later by being honest early about whether your app will face concurrent writes.
FAQ
Is SQLite good enough for production? Sometimes. For low-write or mostly-read apps and local tools, SQLite is genuinely production-grade. For many concurrent writers, Postgres is the better fit.
What is the main difference between SQLite and Postgres? SQLite is an embedded, single-file database with no server and one writer at a time. Postgres is a separate server that handles many concurrent writers and larger workloads.

[P6] (from SQLite vs Postgres 2026: Which Database to Use — ByteLedger)
Both are free and trusted; they simply fit different stages.
Which should you choose?
- You are prototyping or building a small app. Choose SQLite. Zero setup gets you shipping immediately.
- You have many users writing data at the same time. Choose Postgres; its concurrency handling is the whole point.
- You build a mobile or desktop app with local storage. SQLite is the standard embedded choice.
- You need advanced types, extensions, or full-text search. Postgres offers far more out of the box. See what an SQL query is.
- You expect to grow into production traffic. Start on SQLite if it is simplest, but plan a clean path to Postgres.
- You cannot decide for a new web app. If real users will write concurrently, default to Postgres; otherwise SQLite is plenty.

[P7] (from SQLite vs PostgreSQL for Student Projects)
PostgreSQL has roles, passwords, and fine-grained permissions: you can give the web application a user that can only read and write specific tables, give a reporting tool read-only access, and keep an admin account separate. Combined with TLS connections, this is the model expected when data is shared or sensitive.

## Five project shapes, five answers

1. **Android or desktop app storing its own data** — SQLite. It is the platform-standard choice, works offline, and needs no server. (On Android you would normally use Room on top of SQLite.)
2. **College project demonstrated from one laptop** — SQLite, unless the project is specifically about database administration. Zero setup means the demo starts when your code starts.
3. **IoT data logger on a Raspberry Pi or gateway** — SQLite. One process appending readings, surviving power cuts with WAL mode, and the whole history is one file you can copy off the device.

[P8] (from SQLite vs PostgreSQL for Student Projects)
## How each one actually works

**SQLite** is not a server. It is a C library linked into your application, and the entire database — tables, indexes, everything — lives in one ordinary file. Your code opens that file and runs SQL through the library. There is nothing to install, no port to configure, and no separate process to keep alive. This is why SQLite is inside every Android phone, every browser, and countless desktop applications: it is the default answer when an application needs structured storage for itself.

**PostgreSQL** is a client-server database. A server process owns the data files, and your application connects to it — usually over TCP — authenticates as a database user, and sends queries. The server coordinates many simultaneous connections, enforces permissions, and keeps working even if your application restarts. That separation is exactly what a multi-user web application needs, and exactly the overhead a single-user desktop tool does not.

````

## Errors and warnings

(none)

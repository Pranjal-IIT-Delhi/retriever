"""Keeping details from the user's files out of web searches.

The planner and the extraction step read passages from the user's files, so a web search they
write can carry a name, number or detail from those files ("Halvorsen budget 184,000"). That is
allowed by default (`file_privacy=off`), since questions that bridge a file to the web need it
("the country of the city our company was founded in": only the files name the city). With
`RETRIEVER_FILE_PRIVACY=strict`, while the user's folders are in use, every web search keeps only:

- words the user typed (the question, and the answer to a clarifying question);
- words not seen in their files during this run;
- common words that reveal nothing ("the", "how", "which").

A search with too little left is not made.
"""

from __future__ import annotations

import re

_TOKEN_RE = re.compile(r"[^\W_]+(?:[.,'’-][^\W_]+)*")
_PART_RE = re.compile(r"[^\W_]+")


def _wordset(text: str) -> frozenset[str]:
    return frozenset(text.split())


# Too common to reveal anything about a file.
_COMMON = _wordset(
    """
    a an the and or but if of in on at to for from by with as into about than then that this these
    those is are was were be been being do does did has have had it its which what when where who
    whom whose why how not no vs versus per
    """
)

MAX_QUERY_WORDS = 12


def _forms(token: str) -> set[str]:
    """A token's lowercase parts and their joined form: "184,000" gives 184, 000 and 184000, so
    the number cannot be sent written another way. Single letters ("'s") are left out."""
    parts = [p for p in _PART_RE.findall(token.lower()) if len(p) > 1 or p.isdigit()]
    return {"".join(parts), *parts} if parts else set()


def words_of(text: str) -> set[str]:
    out: set[str] = set()
    for token in _TOKEN_RE.findall(text):
        out |= _forms(token)
    return out


def web_safe(query: str, user_words: set[str], private_words: set[str]) -> str:
    """`query` without words seen in the user's files (unless the user typed them).

    Empty when fewer than two meaningful words are left: such a search finds nothing useful,
    and a wrong search is worse than none."""
    kept = []
    for token in _TOKEN_RE.findall(query):
        forms = _forms(token)
        if forms and all(f in user_words or f in _COMMON or f not in private_words for f in forms):
            kept.append(token)
    kept = kept[:MAX_QUERY_WORDS]
    meaningful = [t for t in kept if not _forms(t) <= _COMMON]
    return " ".join(kept) if len(meaningful) >= 2 else ""

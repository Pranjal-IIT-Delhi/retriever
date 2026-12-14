"""Does a text state an expected answer? Shared by the grader (run_evals.py) and the loss trace
(trace_losses.py), so both read answers the same way.

Three levels, strongest first:

* ``exact``: the expected value, or one of its aliases, appears as a whole word or number
  ("7" is not found inside "2017", nor "10" inside "10.5"; case is ignored).
* ``equivalent``: the same date or number written another way, compared as parsed values:
  "30 October 1997", "Oct. 30, 1997" and "1997-10-30" are one date; "299,792,458" and
  "299 792 458" one number. Over half of lexical-match failures are answers like these
  (Kamalloo et al., ACL 2023).
* ``partial``: only part of the answer, for the trace only, never for grading: a date with the
  right day and month but no year, or a name with its last word and at least half its words.

Code compares only what it can compare exactly (rule 3 of the roadmap): words, dates, numbers.
Whether "her rough singing style" means "she was considered too rough" is left to a person, through
the review file the grader writes.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

MONTHS = {
    "january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6, "july": 7,
    "august": 8, "september": 9, "october": 10, "november": 11, "december": 12,
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "jun": 6, "jul": 7, "aug": 8, "sep": 9, "sept": 9,
    "oct": 10, "nov": 11, "dec": 12,
}
_MONTH = r"(?P<month>" + "|".join(sorted(MONTHS, key=len, reverse=True)) + r")\.?"
_DAY = r"(?P<day>[0-3]?\d)(?:st|nd|rd|th)?"
_YEAR = r"(?P<year>\d{4})"
_DATE_PATTERNS = [
    re.compile(rf"(?<![\w]){_DAY}\s+(?:of\s+)?{_MONTH}(?:,?\s+{_YEAR})?(?![\w])", re.IGNORECASE),
    re.compile(rf"(?<![\w]){_MONTH}\s+{_DAY}(?:,?\s+{_YEAR})?(?![\w])", re.IGNORECASE),
    re.compile(r"(?<![\w])(?P<year>\d{4})-(?P<month>[01]\d)-(?P<day>[0-3]\d)(?![\w])"),
]
# a number: digits with optional thousands separators (comma, space, thin space) and decimals
_NUMBER = re.compile(r"(?<![\w.,])-?\d{1,3}(?:[,   ]\d{3})+(?:\.\d+)?(?![\w]|[.,]\d)"
                     r"|(?<![\w.,])-?\d+(?:\.\d+)?(?![\w]|[.,]\d)")
_WORD = re.compile(r"[^\W_]+", re.UNICODE)
_UNITS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven",
          "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
_TENS = ["twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]
# "zero" and "one" are left out: "one of the first" is rarely the number 1
NUMBER_WORDS = {w: i for i, w in enumerate(_UNITS) if i > 1} | {
    f"{t}{sep}{u}" if u else t: 20 + 10 * i + j
    for i, t in enumerate(_TENS) for j, u in enumerate(["", *_UNITS[1:10]]) for sep in ("-", " ")
}
_NUMBER_WORD = re.compile(r"(?<![\w-])(" + "|".join(sorted(map(re.escape, NUMBER_WORDS), key=len, reverse=True)) + r")(?![\w-])",
                          re.IGNORECASE)


@dataclass(frozen=True)
class Date:
    day: int
    month: int
    year: int | None


def dates(text: str) -> list[Date]:
    """Every date with a day and a month in the text (the year when it is written next to them)."""
    found = []
    for pattern in _DATE_PATTERNS:
        for m in pattern.finditer(text):
            month = m.group("month")
            month_no = int(month) if month.isdigit() else MONTHS[month.lower().rstrip(".")]
            day = int(m.group("day"))
            if 1 <= day <= 31 and 1 <= month_no <= 12:
                year = m.group("year")
                found.append(Date(day, month_no, int(year) if year else None))
    return found


def numbers(text: str) -> list[float]:
    """Every number in the text, thousands separators removed; numbers under 100 written as words
    ("twenty-seven") count too."""
    out = [float(NUMBER_WORDS[m.group(1).lower()]) for m in _NUMBER_WORD.finditer(text)]
    for m in _NUMBER.finditer(text):
        raw = re.sub(r"[,   ]", "", m.group())
        try:
            out.append(float(raw))
        except ValueError:
            continue
    return out


def _exact(text: str, value: str) -> bool:
    return bool(value) and re.search(rf"(?<![\w]){re.escape(value)}(?![\w]|[.,]\d)", text, re.IGNORECASE) is not None


def _words(text: str) -> list[str]:
    return [w.lower() for w in _WORD.findall(text)]


def match(text: str, expected: list[str], aliases: list[str] | None = None) -> str | None:
    """"exact", "equivalent", "partial" or None: how well `text` states one of the expected values."""
    values = [v for v in [*expected, *(aliases or [])] if v]
    if any(_exact(text, v) for v in values):
        return "exact"
    text_dates = None
    text_numbers = None
    partial = False
    for value in values:
        wanted = dates(value)
        if wanted:
            text_dates = dates(text) if text_dates is None else text_dates
            w = wanted[0]
            for d in text_dates:
                if (d.day, d.month) == (w.day, w.month):
                    if w.year is None or d.year == w.year:
                        return "equivalent"
                    if d.year is None:
                        partial = True
            continue
        if re.fullmatch(r"\s*-?[\d,.   ]+\s*", value):
            want = numbers(value)
            if len(want) == 1:
                text_numbers = numbers(text) if text_numbers is None else text_numbers
                if want[0] in text_numbers:
                    return "equivalent"
            continue
        words = _words(value)
        if len(words) >= 2:
            have = set(_words(text))
            hits = sum(w in have for w in words)
            if words[-1] in have and hits * 2 >= len(words):
                partial = True
    return "partial" if partial else None


def states(text: str, expected: list[str], aliases: list[str] | None = None) -> bool:
    """Whether the text states the answer, for grading: an exact or equivalent match."""
    return match(text, expected, aliases) in ("exact", "equivalent")


def short_answer(markdown: str) -> str:
    """The direct reply of a rendered answer: its first bold quote line that is not a notice."""
    for line in (markdown or "").splitlines():
        m = re.match(r"> \*\*(.+?)\*\*", line)
        if m and not m.group(1).startswith("Note:"):
            return m.group(1).strip()
    return ""

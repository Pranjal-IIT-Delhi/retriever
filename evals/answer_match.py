"""Does a text state an expected answer? Shared by the grader (run_evals.py) and the loss trace
(trace_losses.py), so both read answers the same way.

Three levels, strongest first:

* ``exact``: the expected value, or one of its aliases, appears as a whole word or number
  ("7" is not found inside "2017", nor "10" inside "10.5"; case is ignored).
* ``equivalent``: the same date or number written another way, compared as parsed values:
  "30 October 1997", "Oct. 30, 1997" and "1997-10-30" are one date; "299,792,458" and
  "299 792 458" one number. Over half of lexical-match failures are answers like these
  (Kamalloo et al., ACL 2023). An answer of a month and year ("March 2012") is stated by any date
  in that month and year ("entry into force on March 15, 2012", simpleqa-464, 2026-12-19).
  A number in an age ("the ten year old Kunihiko", "aged 10") states no other quantity: it counts
  only when the answer itself speaks of years or age (simpleqa-2876, 2026-12-19).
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


_MONTH_YEAR = re.compile(rf"(?<![\w]){_MONTH}\s+{_YEAR}(?![\w])", re.IGNORECASE)
# an answer that is only a month and a year ("March 2012", "2012-03"), with no day
_MONTH_YEAR_ONLY = re.compile(rf"(?:{_MONTH}\s+{_YEAR}|\d{{4}}-[01]\d)", re.IGNORECASE)
_ISO_MONTH = re.compile(r"(?<![\w])(?P<year>\d{4})-(?P<month>[01]\d)(?:-[0-3]\d)?(?![\w])")
# "ten year old", "10-year-old", "10 years old", "aged 10", "age 10": the number is an age
_AGE_AFTER = re.compile(r"^[\s-]*(?:years?[\s-]+old|year-old|yrs?[\s-]+old)\b", re.IGNORECASE)
_AGE_BEFORE = re.compile(r"\b(?:aged?|at the age of)\s*$", re.IGNORECASE)


def month_years(text: str) -> set[tuple[int, int]]:
    """(month, year) of every date in the text that has both: "March 2012", "March 15, 2012",
    "15 March 2012", "2012-03-15"."""
    found = {(d.month, d.year) for d in dates(text) if d.year is not None}
    for m in _MONTH_YEAR.finditer(text):
        found.add((MONTHS[m.group("month").lower().rstrip(".")], int(m.group("year"))))
    for m in _ISO_MONTH.finditer(text):
        if 1 <= int(m.group("month")) <= 12:
            found.add((int(m.group("month")), int(m.group("year"))))
    return found


def _is_age(text: str, start: int, end: int) -> bool:
    return bool(_AGE_AFTER.match(text[end:end + 16]) or _AGE_BEFORE.search(text[max(0, start - 20):start]))


def numbers(text: str, ages: bool = True) -> list[float]:
    """Every number in the text, thousands separators removed; numbers under 100 written as words
    ("twenty-seven") count too. ages=False leaves out numbers that are ages ("ten year old")."""
    out = [float(NUMBER_WORDS[m.group(1).lower()]) for m in _NUMBER_WORD.finditer(text)
           if ages or not _is_age(text, m.start(), m.end())]
    for m in _NUMBER.finditer(text):
        if not ages and _is_age(text, m.start(), m.end()):
            continue
        raw = re.sub(r"[,   ]", "", m.group())
        try:
            out.append(float(raw))
        except ValueError:
            continue
    return out


def _exact(text: str, value: str) -> bool:
    if not value:
        return False
    # a boundary only where the value has a word character at that end: "+5:45" is in "UTC+5:45"
    # (gen-072, 2026-12-20: all three top passages said "UTC+5:45" and were graded as missing it)
    left = r"(?<![\w])" if re.match(r"\w", value) else ""
    right = r"(?![\w]|[.,]\d)" if re.search(r"\w$", value) else ""
    for m in re.finditer(rf"{left}{re.escape(value)}{right}", text, re.IGNORECASE):
        if not (re.fullmatch(r"\s*-?[\d,.   ]+\s*", value) and _is_age(text, m.start(), m.end())):
            return True
    return False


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
        if _MONTH_YEAR_ONLY.fullmatch(value.strip()) and (wanted_my := month_years(value)):
            if wanted_my & month_years(text):
                return "equivalent"
            continue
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
                text_numbers = numbers(text, ages=False) if text_numbers is None else text_numbers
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

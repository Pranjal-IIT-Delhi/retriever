"""Calculations the writer asks for, done by code.

A model is good at deciding *what* to calculate ("years between 1969 and 2011", "this wingspan
in feet") and unreliable at the arithmetic itself. So the writer gives an expression, and code
works it out (the Program-of-Thoughts / PAL pattern):

    2011 - 1969            arithmetic, with + - * / ( ) and round(x, n)
    3.2 m to ft            a unit conversion, done by Pint ("19,340 ft in m", "100 degC to degF")

Code checks two things, neither of them meaning: every number used comes from the cited quotes
(plus a few constants such as 2 or 100, for halves and percentages), and the result is computed,
not written by the model. Whether the calculation answers the question is for the meaning check.
"""

from __future__ import annotations

import math
import re
import unicodedata
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from functools import cache

from simpleeval import SimpleEval

# A number, with optional thousands separators and decimals; not part of a word (CO2, km2) or
# of a longer number.
_NUMBER_RE = re.compile(r"(?<![\w.,])(\d{1,3}(?:[,    ]\d{3})+(?!\d)|\d+)(\.\d+)?")
_FRACTION_RE = re.compile(r"(?<![\w.,])(?:(\d+)\s+)?(\d+)\s*[/⁄]\s*(\d+)(?![\d/])")
_WORDS = (
    "zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
    "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty",
)
# Numbers a calculation may use without a source: small counts, halves, percentages.
CONSTANTS = frozenset(Decimal(n) for n in (*range(11), 100, 1000))
# "<arithmetic> <unit> to|in <unit>"
_CONVERSION_RE = re.compile(r"(?P<amount>.*?[\d)])\s*(?P<src>[^\W\d_][^()]*?)\s+(?:to|in|into)\s+(?P<dst>[^\W\d_][^()]*)")
_QUANTITY = r"(\d[\d,]*(?:\.\d+)?)\s*([^\W\d_]{0,12})"  # "508.2 m", "2011"
# A value and no calculation, perhaps with its conversion as the page gives it: "508.2 m (1,667 ft)"
_COPIED_RE = re.compile(rf"{_QUANTITY}(?:\s*\({_QUANTITY}\))?")
# A sum or difference with the unit written after each number: "508.2 m - 451.9 m"
_WITH_UNITS_RE = re.compile(rf"{_QUANTITY}(?:\s*[-+]\s*{_QUANTITY})+")


class CalcError(ValueError):
    pass


@dataclass
class Calculation:
    value: float
    result: str  # the value as shown, e.g. "42" or "10.5"
    shown: str  # the whole calculation, e.g. "2011 − 1969 = 42" or "3.2 m = 10.5 ft"
    unit: str = ""  # the unit the writer gave every number of a sum or difference


def copied_value(expr: str, quotes: list[str]) -> tuple[str, str] | None:
    """The value and its unit where `expr` only repeats one the quotes state: nothing to work out. A model
    whose server makes it fill every field writes these ("508.2 m (1,667 ft)", gen-009, 2026-12-27)."""
    text = " ".join(unicodedata.normalize("NFKC", expr).split())
    found = _COPIED_RE.fullmatch(text)
    if not found or not set(find_numbers(text)) <= source_numbers(quotes):
        return None
    return text, found[2]


def find_numbers(text: str) -> list[Decimal]:
    out = []
    for m in _NUMBER_RE.finditer(unicodedata.normalize("NFKC", text)):
        try:
            out.append(Decimal(re.sub(r"\D", "", m.group(1)) + (m.group(2) or "")))
        except InvalidOperation:
            continue
    return out


def source_numbers(texts: list[str]) -> set[Decimal]:
    """Every number the texts state: digits, fractions ("23 1/2", "½") and words up to twenty."""
    values = {v for t in texts for v in find_numbers(t)}
    for t in texts:
        for whole, num, den in _FRACTION_RE.findall(unicodedata.normalize("NFKC", t)):
            if int(den) and int(num) < int(den):
                value = Decimal(int(whole or 0)) + Decimal(int(num)) / Decimal(int(den))
                values.add(value.quantize(Decimal("0.01")).normalize())
        values |= {Decimal(_WORDS.index(w)) for w in re.findall(r"[a-z]+", t.lower()) if w in _WORDS}
    return values


@cache
def _units():
    import pint

    return pint.UnitRegistry()


def _clean(expr: str) -> str:
    expr = unicodedata.normalize("NFKC", expr).translate(str.maketrans({"×": "*", "−": "-", "÷": "/", "–": "-"}))
    return re.sub(r"(?<=\d)[,  ](?=\d{3}\b)", "", expr).strip()  # 19,340 -> 19340


def fmt(value: float) -> str:
    """A readable result: whole numbers above 100, one decimal from 10, three figures below."""
    if not math.isfinite(value):
        raise CalcError("the result is not a number")
    size = abs(value)
    if size >= 100 or value == int(value):
        return f"{round(value):,}"
    if size >= 10:
        return f"{value:.1f}".rstrip("0").rstrip(".")
    return f"{value:.3g}"


def evaluate(expr: str, quotes: list[str]) -> Calculation:
    """Work out `expr`, using only numbers from `quotes` (and CONSTANTS)."""
    expr = _clean(expr)
    if not expr:
        raise CalcError("empty calculation")
    unit = ""
    if _WITH_UNITS_RE.fullmatch(expr):
        units = {u for _, u in re.findall(_QUANTITY, expr)}
        if len(units) == 1 and (unit := units.pop()):
            expr = re.sub(rf"(?<=\d)\s*{unit}\b", "", expr)
    conversion = _CONVERSION_RE.fullmatch(expr)
    amount = conversion["amount"] if conversion else expr

    cited = source_numbers(quotes)
    for number in find_numbers(amount):
        if number not in cited and number not in CONSTANTS:
            raise CalcError(f"{number} is not in the cited quotes")
    try:
        value = SimpleEval(functions={"round": round, "abs": abs, "min": min, "max": max}, names={}).eval(amount)
        value = float(value)
    except Exception as exc:  # simpleeval raises many types for bad input
        raise CalcError(f"cannot work out {amount!r}: {exc}") from exc

    pretty = amount.replace("*", "×").replace(" - ", " − ")
    if not conversion:
        result = fmt(value)
        return Calculation(value, result, f"{pretty} = {result}" + (f" {unit}" if unit else ""), unit)
    src, dst = conversion["src"].strip(), conversion["dst"].strip()
    try:
        converted = float(_units().Quantity(value, src).to(dst).magnitude)
    except Exception as exc:  # pint raises its own errors for unknown or mismatched units
        raise CalcError(f"cannot convert {src} to {dst}: {exc}") from exc
    result = fmt(converted)
    return Calculation(converted, result, f"{pretty} {src} = {result} {dst}")

"""Calculations the writer asks for, worked out by code (retriever/calc.py)."""

import pytest

from retriever.calc import CalcError, copied_value, evaluate, fmt

QUOTES = [
    "Halvorsen Kite Works was founded in Bergen in 2011",
    "The second was Apollo 11, which landed on the moon in 1969.",
    "The Falcon kite has a wingspan of 3.2 metres",
    "At 19,340 feet, it is the tallest mountain in Africa.",
]


@pytest.mark.parametrize(
    ("expr", "result", "shown"),
    [
        ("2011 - 1969", "42", "2011 − 1969 = 42"),  # both-moon-years
        ("3.2 m to ft", "10.5", "3.2 m = 10.5 ft"),  # local-wingspan-feet
        ("3.2 metres in feet", "10.5", "3.2 metres = 10.5 feet"),
        ("19,340 ft to m", "5,895", "19340 ft = 5,895 m"),  # the Kilimanjaro claim the number rule dropped
        ("(2011 - 1969) / 2", "21", "(2011 − 1969) / 2 = 21"),  # small constants are allowed
        ("2011 − 1969", "42", "2011 − 1969 = 42"),  # typographic minus
    ],
)
def test_calculations_are_worked_out_by_code(expr, result, shown):
    calc = evaluate(expr, QUOTES)
    assert (calc.result, calc.shown) == (result, shown)


@pytest.mark.parametrize(
    ("expr", "reason"),
    [
        ("2012 - 1969", "2012 is not in the cited quotes"),
        ("round(3.2 * 3.28084, 1)", "3.28084 is not in the cited quotes"),  # a factor from memory: use a conversion
        ("3.2 m to kg", "cannot convert"),
        ('__import__("os").system("ls")', "cannot work out"),
        ("", "empty"),
    ],
)
def test_calculations_with_uncited_numbers_or_bad_input_are_refused(expr, reason):
    with pytest.raises(CalcError, match=reason):
        evaluate(expr, QUOTES)


@pytest.mark.parametrize(("value", "shown"), [(42.0, "42"), (10.4987, "10.5"), (5894.83, "5,895"), (0.03149, "0.0315")])
def test_results_are_shown_readably(value, shown):
    assert fmt(value) == shown


HEIGHTS = ["Taipei 101 was the tallest, at 508.2 m (1,667 ft), exceeding the Petronas Towers at 451.9 m (1,483 ft)."]


def test_a_difference_may_carry_its_unit():  # gen-009: qwen3.8-27b in strict mode
    calc = evaluate("508.2 m - 451.9 m", HEIGHTS)
    assert (calc.result, calc.unit, calc.shown) == ("56.3", "m", "508.2 − 451.9 = 56.3 m")
    with pytest.raises(CalcError):
        evaluate("508.2 m - 1483 ft", HEIGHTS)  # different units
    with pytest.raises(CalcError, match="not in the cited"):
        evaluate("508.2 m - 400 m", HEIGHTS)


@pytest.mark.parametrize(("expr", "value"), [
    ("508.2 m (1,667 ft)", ("508.2 m (1,667 ft)", "m")), ("451.9 m", ("451.9 m", "m")), ("1483", ("1483", "")),
    ("509 m", None),  # no quote states it
    ("508.2 m - 451.9 m", None), ("508.2 m to ft", None), ("", None),
])
def test_a_value_the_quotes_state_is_not_a_calculation(expr, value):
    assert copied_value(expr, HEIGHTS) == value

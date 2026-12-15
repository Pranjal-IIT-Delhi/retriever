"""The statement-to-passage benchmark (evals/statement_bench.py), offline: a fake model stands in for HHEM."""

import importlib.util
import json
import sys
from pathlib import Path

import pytest

from retriever.models import Passage

EVALS = Path(__file__).resolve().parents[2] / "evals"

PAGE = (
    "Deputy Speakers\n"
    "| Order | Deputy Speaker | Time Duration |\n"
    "|---|---|---|\n"
    "| 12 | Ashraf Khatoon Abbasi | 1988–1990 |\n"
    "| 13 | Mohammad Nawaz Khokhar | 1990–1993 |\n"
    "\n"
    "Khokhar later sat for Islamabad.\n"
)


def load():
    sys.path.insert(0, str(EVALS))
    spec = importlib.util.spec_from_file_location("statement_bench", EVALS / "statement_bench.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def passage(text: str, page: str = PAGE, context: str = "") -> Passage:
    return Passage(url="https://example.org/a", title="Deputy Speakers", text=text, start=page.index(text), context=context)


def test_table_rows_are_read_as_row_sentences_and_the_header_and_rule_go():
    sb = load()
    body, table = sb.passage_body(PAGE, passage(PAGE.strip()))
    assert table
    assert "|" not in body
    assert "Order: 13; Deputy Speaker: Mohammad Nawaz Khokhar; Time Duration: 1990–1993." in body
    assert "Khokhar later sat for Islamabad." in body  # prose stays as written
    assert body.count("Order:") == 2  # one sentence a row; the header row is not one


def test_a_passage_inside_a_table_keeps_the_column_names_its_context_would_give():
    sb = load()
    row = "| 13 | Mohammad Nawaz Khokhar | 1990–1993 |"
    body, table = sb.passage_body(PAGE, passage(row, context="Deputy Speakers; | Order | Deputy Speaker | Time Duration |"))
    assert table
    assert body == "Deputy Speakers. Order: 13; Deputy Speaker: Mohammad Nawaz Khokhar; Time Duration: 1990–1993."


def test_prose_keeps_its_list_context_in_front_and_is_not_a_table():
    sb = load()
    page = "Winners\n- 1995: David DeWitt\n- 1996: C. Mohan\n"
    p = Passage(url="u", text="- 1996: C. Mohan", start=page.index("- 1996"), context="Winners")
    assert sb.passage_body(page, p) == ("Winners\n- 1996: C. Mohan", False)


def test_a_table_line_that_gives_no_row_sentence_does_not_make_a_table():
    """2343 (2026-12-15): empty infobox rows flagged a prose passage as a table."""
    sb = load()
    page = "| | |\nEmilio Palma was born on 7 January 1978.\n"
    body, table = sb.passage_body(page, Passage(url="u", text=page.strip(), start=0))
    assert not table
    assert body == "Emilio Palma was born on 7 January 1978."


def test_premise_puts_the_question_and_the_page_label_in_front():
    sb = load()
    assert sb.premise("Who?", "Deputy Speakers", "Body.") == "Question: Who?\n\n(Deputy Speakers) Body."
    assert sb.premise("Who?", "Deputy Speakers", "Body.", with_question=False) == "(Deputy Speakers) Body."
    assert sb.premise("", "", "Body.") == "Body."


def test_pick_takes_the_first_passage_that_states_the_answer():
    sb = load()
    a = Passage(url="u", text="He was born in 1977.", start=0)
    b = Passage(url="u", text="He was born on 7 January 1978.", start=30)
    c = Passage(url="u", text="Later, in January 1978 ...", start=60)
    answer, others = sb.pick([a, b, c], ["7 January"], None)
    assert answer is b
    assert others == [a, c]
    assert sb.stating([a, b, c], ["7 January"], None) == [b]


def record(**extra) -> dict:
    def rec(start: int, body: str, table: bool = False) -> dict:
        return {"url": "https://example.org/a", "start": start, "title": "Page", "text": body, "context": "",
                "body": body, "table": table}

    return {"id": "q1", "question": "Who was the 13th Deputy Speaker?", "expected": ["Khokhar"],
            "answer": rec(0, "The 13th Deputy Speaker was Mohammad Nawaz Khokhar."),
            "others": [rec(100, "The assembly met in Karachi.")],
            "tables": [rec(200, "Order: 13; Deputy Speaker: Mohammad Nawaz Khokhar.", table=True)], **extra}


def case(kind: str, start: int, statement: str = "The 13th Deputy Speaker was Mohammad Nawaz Khokhar.") -> dict:
    return {"id": "q1", "kind": kind, "statement": statement, "url": "https://example.org/a", "start": start}


def test_cited_finds_the_passage_by_url_and_start_and_refuses_one_it_does_not_hold():
    sb = load()
    records = {"q1": record()}
    assert sb.cited(case("U2", 100), records)["body"] == "The assembly met in Karachi."
    assert sb.cited(case("S1", 200), records)["table"]
    with pytest.raises(KeyError):
        sb.cited(case("S1", 999), records)


def test_load_cases_refuses_an_unknown_kind_or_an_empty_statement(tmp_path):
    sb = load()
    path = tmp_path / "cases.jsonl"
    path.write_text(json.dumps(case("S1", 0)) + "\n\n")
    assert len(sb.load_cases(path)) == 1
    path.write_text(json.dumps(case("X9", 0)) + "\n")
    with pytest.raises(ValueError):
        sb.load_cases(path)
    path.write_text(json.dumps(case("S1", 0, statement=" ")) + "\n")
    with pytest.raises(ValueError):
        sb.load_cases(path)


class FakeHHEM:
    """Supported when the premise holds the hypothesis's last word (a name), else not."""

    def __init__(self):
        self.pairs = []

    def score(self, pairs):
        self.pairs.extend(pairs)
        return [0.9 if hyp.rstrip(".").split()[-1] in prem else 0.1 for prem, hyp in pairs]


def test_evaluate_scores_each_class_each_kind_and_the_table_passages():
    sb = load()
    records = {"q1": record()}
    cases = [
        case("S1", 0),
        case("S2", 0, "Mohammad Nawaz Khokhar was the 13th one."),  # the fake model misses this paraphrase
        case("U1", 0, "The 13th Deputy Speaker was Syed Zafar Ali Shah."),
        case("U2", 100),
        case("S1", 200),
        case("U1", 200, "The 13th Deputy Speaker was Syed Zafar Ali Shah."),
    ]
    hhem = FakeHHEM()
    result = sb.evaluate(cases, records, hhem)
    q = result["with_question"]
    assert result["cases"] == 6
    assert q["unsupported_caught"] == 100.0
    assert q["supported_kept"] == pytest.approx(66.67)
    assert q["balanced_accuracy"] == pytest.approx(83.33, abs=0.01)
    assert q["per_kind"] == {"S1": "2 of 2", "S2": "0 of 1", "U1": "2 of 2", "U2": "1 of 1"}
    assert q["table"]["cases"] == 2
    assert q["table"]["balanced_accuracy"] == 100.0
    assert [w["kind"] for w in result["wrong"]] == ["S2"]
    premises = [p for p, _ in hhem.pairs]
    assert premises[0].startswith("Question: Who was the 13th Deputy Speaker?\n\n(Page) ")
    assert premises[6] == "(Page) The 13th Deputy Speaker was Mohammad Nawaz Khokhar."  # passage alone

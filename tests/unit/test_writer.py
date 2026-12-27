from retriever.models import AnswerDraft
from retriever.writer import sanitize

VALID = {"C1", "C2", "C3"}


def draft(**kwargs) -> AnswerDraft:
    base = {"title": "T", "tldr": {"text": "Answer.", "claims": ["C1"]}}
    base.update(kwargs)
    return AnswerDraft.model_validate(base)


def test_items_without_verified_claims_are_removed():
    d = sanitize(
        draft(
            key_points=[
                {"term": "Real", "text": "Backed.", "claims": ["c2"]},
                {"term": "Fake", "text": "Unbacked.", "claims": ["C99"]},
                {"term": "None", "text": "No ids.", "claims": []},
            ],
            steps=[{"text": "Step", "claims": ["[C3]"]}],
        ),
        VALID,
    )
    assert [k.term for k in d.key_points] == ["Real"]
    assert d.key_points[0].claims == ["C2"]
    assert d.steps[0].claims == ["C3"]


def test_tldr_without_citation_is_replaced_by_first_cited_point():
    d = sanitize(draft(tldr={"text": "Made up.", "claims": []}, key_points=[{"term": "X", "text": "is Y", "claims": ["C1"]}]), VALID)
    assert d.tldr.text == "X: is Y"
    assert d.tldr.claims == ["C1"]


def test_sections_keep_model_order_drop_empty_and_add_forgotten():
    d = sanitize(
        draft(
            sections=["steps", "table", "key_points"],
            key_points=[{"term": "A", "text": "b", "claims": ["C1"]}],
            caveats=[{"text": "careful", "claims": ["C2"]}],
        ),
        VALID,
    )
    assert d.sections == ["key_points", "caveats"]


def test_table_rows_are_padded_to_column_count():
    d = sanitize(
        draft(table={"title": "Compare", "columns": ["Item", "Value"], "rows": [
            {"cells": ["a"], "claims": ["C1"]},
            {"cells": ["b", "2", "extra"], "claims": ["C2"]},
            {"cells": ["c", "3"], "claims": []},
        ]}),
        VALID,
    )
    assert [r.cells for r in d.table.rows] == [["a", ""], ["b", "2"]]


def test_limits_are_enforced():
    d = sanitize(draft(key_points=[{"term": str(i), "text": "t", "claims": ["C1"]} for i in range(9)]), VALID)
    assert len(d.key_points) == 5


def test_a_point_said_again_word_for_word_is_shown_once_and_the_order_kept():
    """qwen3.8-27b wrote the same key point five times (2026-12-27)."""
    from retriever.models import AnswerDraft, Cited, KeyPoint
    from retriever.writer import sanitize

    def point(text):
        return KeyPoint(term="t", text=text, claims=["C1"])

    draft = AnswerDraft(title="t", tldr=Cited(text="x", claims=["C1"]), sections=["key_points"],
                        key_points=[point("Opened in 2012."), point("It has 500 beds."), point("opened  in 2012."),
                                    *[point("Opened in 2012.")] * 3, point("It is red.")],
                        caveats=[Cited(text="One source.", claims=["C1"])] * 2)
    done = sanitize(draft, {"C1"})
    assert [p.text for p in done.key_points] == ["Opened in 2012.", "It has 500 beds.", "It is red."]
    assert len(done.caveats) == 1

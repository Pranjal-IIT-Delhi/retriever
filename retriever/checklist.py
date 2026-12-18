"""The live plan checklist (decision 8): what the run is doing, item by item.

The plan is data (sub-questions with dependencies), and the checklist follows it: one item per
planned sub-question, review follow-ups added as new items, then writing and checking the answer.
Each change sends the whole checklist as a "checklist" event (JSON), so the web page and the
terminal redraw it in place; the final checklist is saved in the report, so it can be compared with
the run's findings and stats.

States: waiting, searching, reading, working (writing or checking), done, nothing (nothing
verified was found), error, skipped (never run: the budget ran out or the step was not needed).
"""

from __future__ import annotations

import json
from collections.abc import Callable

from .models import ChecklistItem, Finding

FINISHED = {"done", "nothing", "error", "skipped"}


class Checklist:
    def __init__(self, emit: Callable[[str, str], None] | None = None):
        self._items: dict[str, ChecklistItem] = {}
        self._emit = emit

    def __contains__(self, item_id: str) -> bool:
        return item_id in self._items

    @property
    def items(self) -> list[ChecklistItem]:
        return list(self._items.values())

    def add(self, item_id: str, text: str, kind: str, *, before: str | None = None) -> None:
        """Add an item (once), at the end or before another item (follow-ups go before writing)."""
        if item_id in self._items:
            return
        item = ChecklistItem(id=item_id, text=text, kind=kind)
        if before in self._items:
            ordered = list(self._items.items())
            at = [k for k, _ in ordered].index(before)
            ordered.insert(at, (item_id, item))
            self._items = dict(ordered)
        else:
            self._items[item_id] = item
        self._changed()

    def clear(self) -> None:
        """Drop every item: the run switched to a new plan (framework mode handing over to the planner)."""
        if self._items:
            self._items = {}
            self._changed()

    def update(self, item_id: str, **changes) -> None:
        item = self._items.get(item_id)
        if item is None:
            return
        for name, value in changes.items():
            setattr(item, name, value)
        self._changed()

    def finish_research(self, finding: Finding) -> None:
        """The final state of a sub-question, taken from its finding (the saved record of the run)."""
        if finding.status == "error":
            state = "error"
        elif finding.claim_ids:
            state = "done"
        else:
            state = "nothing"
        self.update(finding.subquestion_id, state=state, facts=len(finding.claim_ids), searches=list(finding.queries),
                    pages=len(finding.pages_read), note=finding.note)

    def close(self) -> None:
        """At the end of a run: anything that never started was skipped."""
        waiting = [i for i in self._items.values() if i.state not in FINISHED]
        for item in waiting:
            item.state = "skipped"
        if waiting:
            self._changed()

    def summary(self) -> str:
        return summary(self.items)

    def as_json(self) -> str:
        return json.dumps([i.model_dump() for i in self._items.values()])

    def _changed(self) -> None:
        if self._emit:
            self._emit("checklist", self.as_json())


def summary(items: list[ChecklistItem]) -> str:
    """One line for when the answer is shown: "2 of 3 research steps found verified facts · 1 found nothing"."""
    research = [i for i in items if i.kind in ("planned", "follow-up")]
    done = sum(i.state == "done" for i in research)
    parts = [f"{done} of {len(research)} research steps found verified facts"]
    for state, words in (("nothing", "found nothing"), ("error", "failed"), ("skipped", "skipped")):
        n = sum(i.state == state for i in research)
        if n:
            parts.append(f"{n} {words}")
    return " · ".join(parts)


ICONS = {"waiting": "○", "searching": "◔", "reading": "◑", "working": "◕", "done": "✓", "nothing": "–", "error": "✗",
         "skipped": "·"}


def describe(item: ChecklistItem | dict) -> tuple[str, str, str]:
    """(icon, text, detail) for one item, as the terminal shows it."""
    item = item if isinstance(item, ChecklistItem) else ChecklistItem.model_validate(item)
    label = f"{item.id}: {item.text}" if item.kind in ("planned", "follow-up") else item.text
    if item.kind == "follow-up":
        label = f"{label} (follow-up)"
    detail = {
        "searching": "searching: " + "; ".join(item.searches) if item.searches else "searching",
        "reading": "reading",
        "working": "working",
        "done": (f"{item.facts} verified fact{'s' * (item.facts != 1)}" + (f" from {item.pages} read" if item.pages else ""))
        if item.kind in ("planned", "follow-up") and (item.facts or not item.note) else (item.note or "done"),
        "nothing": item.note or "nothing verified found",
        "error": item.note or "failed",
        "skipped": item.note or "skipped",
        "waiting": "",
    }[item.state]
    return ICONS[item.state], label, detail

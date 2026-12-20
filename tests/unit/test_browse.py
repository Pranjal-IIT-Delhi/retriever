"""The file picker (browse.py), adding and removing files and folders, and the console's add and
remove commands and menu row. The picker is driven by a list of keys, as the menu is."""

from __future__ import annotations

import io
import os
from pathlib import Path

import pytest
from rich.console import Console

from retriever import browse
from retriever.browse import Browser, add_sources, configured_sources, pick, remove_sources
from retriever.local import LocalIndex, index_path, normalize_folder
from retriever.repl import Repl, parse_command, split_paths


@pytest.fixture
def clean_env(tmp_path, monkeypatch):
    for key in list(os.environ):
        if key.startswith("RETRIEVER_"):
            monkeypatch.delenv(key)
    monkeypatch.setenv("RETRIEVER_CONFIG_DIR", str(tmp_path / "cfg"))
    monkeypatch.setenv("RETRIEVER_EMBEDDING_MODEL", "")  # keywords only: no model download
    monkeypatch.chdir(tmp_path)
    return tmp_path


@pytest.fixture
def tree(tmp_path) -> Path:
    """docs/ with a notes folder, two readable files, a hidden file and a picture."""
    root = tmp_path / "docs"
    (root / "notes").mkdir(parents=True)
    (root / "notes" / "trip.md").write_text("Our visit to the Eiffel Tower is booked for 14 May.", encoding="utf-8")
    (root / "budget.txt").write_text("The 2026 budget is 40,000 euros.", encoding="utf-8")
    (root / "Agenda.md").write_text("Agenda: hiring plan.", encoding="utf-8")
    (root / ".secret.md").write_text("hidden", encoding="utf-8")
    (root / "photo.jpg").write_bytes(b"\xff\xd8")
    (root / ".git").mkdir()
    return root


def names(b: Browser) -> list[str]:
    return [e.name for e in b.entries]


def drawn(b: Browser) -> str:
    buffer = io.StringIO()
    Console(file=buffer, width=400, color_system=None).print(b.view())  # temp paths are long on macOS and Windows
    return buffer.getvalue()


def make() -> tuple[Repl, io.StringIO]:
    buffer = io.StringIO()
    return Repl(Console(file=buffer, width=120, color_system=None), run_question=lambda s, q, c=None: None), buffer


def test_a_folder_lists_folders_first_then_readable_files_and_hides_the_rest(tree):
    b = Browser(where=tree)
    assert names(b) == ["notes", "Agenda.md", "budget.txt"]  # .git, .secret.md and photo.jpg are left out
    assert b.other == 1  # the picture: counted, not listed
    view = drawn(b)
    assert str(tree) in view and "notes" + os.sep in view and "1 other file not listed: we read" in view
    assert "[ ] budget.txt" in view and "32 B" in view  # its size


def test_enter_opens_a_folder_left_goes_back_to_it_and_a_letter_jumps(tree):
    b = Browser(where=tree)
    b.press("enter")  # notes
    assert b.where == tree / "notes" and names(b) == ["trip.md"]
    b.press("left")
    assert b.where == tree and b.entry().name == "notes"  # the cursor is back on the folder it came from
    b.press("b")
    assert b.entry().name == "budget.txt"
    b.press("a")
    assert b.entry().name == "Agenda.md"
    b.press("end")
    assert b.entry().name == "budget.txt"
    b.press("home")
    assert b.entry().name == "notes"


def test_space_ticks_and_the_add_row_adds_the_ticked_ones(tree):
    b = Browser(where=tree)
    b.press("down")  # Agenda.md
    b.press("space")
    assert b.ticked == [normalize_folder(str(tree / "Agenda.md"))]
    assert b.entry().name == "Agenda.md"  # the add row came in above, the cursor stayed on the file
    assert "Add the 1 item ticked" in drawn(b) and "[x] Agenda.md" in drawn(b)
    b.press("up")  # notes
    b.press("space")  # a folder is ticked with Space
    b.press("enter")  # notes is a folder: Enter opens it
    b.press("enter")  # trip.md is a file: Enter ticks it
    assert len(b.ticked) == 3
    b.press("home")
    b.press("enter")  # the add row
    assert b.done and b.chosen == [normalize_folder(str(p)) for p in (tree / "Agenda.md", tree / "notes",
                                                                     tree / "notes" / "trip.md")]


def test_space_again_unticks_and_esc_asks_before_leaving_with_ticks(tree):
    b = Browser(where=tree)
    b.press("space")
    b.press("space")
    assert b.ticked == [] and b.entry().name == "notes"
    b.press("space")
    b.press("esc")
    assert b.asking and not b.done and "Add the 1 item ticked? y add" in drawn(b)
    b.press("n")
    assert b.done and b.chosen == []
    assert pick(Console(file=io.StringIO()), [], keys=iter(["space", "esc", "y"]), start=tree) == [
        normalize_folder(str(tree / "notes"))]
    assert pick(Console(file=io.StringIO()), [], keys=iter(["esc"]), start=tree) == []  # nothing ticked: no question


def test_a_folder_that_cannot_be_opened_says_why_and_stays_where_it_was(tree, monkeypatch):
    real = browse.list_folder

    def refuse(folder):
        if folder.name == "notes":
            raise PermissionError(13, "Permission denied")
        return real(folder)

    monkeypatch.setattr(browse, "list_folder", refuse)
    b = Browser(where=tree)
    b.press("enter")
    assert b.where == tree and f"Cannot open {tree / 'notes'}: no permission." in drawn(b)


def test_on_windows_above_a_drive_the_drives_are_listed(tree, monkeypatch):
    top = Path(tree.anchor)
    monkeypatch.setattr(browse, "drives", lambda: [top, Path("/elsewhere")])
    b = Browser(where=top, windows=True)
    b.press("left")
    assert b.where is None and names(b) == [str(top), str(Path("/elsewhere"))]
    assert b.entry().name == str(top)  # on the drive it came from
    assert "This PC: the drives" in drawn(b)
    b.press("left")  # nothing above the drives
    assert b.where is None
    b.press("enter")
    assert b.where == top
    linux = Browser(where=top, windows=False)
    linux.press("left")
    assert linux.where == top  # the top of the file system


def test_ticking_an_added_source_or_a_whole_drive_says_so(tree, monkeypatch):
    b = Browser(where=tree, known={str(tree / "budget.txt")})
    assert "added" in next(line for line in drawn(b).splitlines() if "budget.txt" in line)
    b.press("end")
    b.press("space")
    assert "is added already" in drawn(b)
    assert browse.whole_place(Path(tree.anchor)) and browse.whole_place(Path.home()) and not browse.whole_place(tree)
    monkeypatch.setattr(Path, "home", lambda: tree / "notes")
    b.press("home")
    b.press("down")  # notes, now the home folder
    b.press("space")
    assert "is a whole drive or your home folder" in drawn(b)


def test_a_file_or_a_folder_is_added_indexed_and_searched(clean_env, tree):
    repl, out = make()
    one = tree / "notes" / "trip.md"
    assert add_sources(repl.out, [str(one), str(tree / "notes"), str(tree)], repl.settings)
    assert configured_sources() == [normalize_folder(str(p)) for p in (one, tree / "notes", tree)]
    assert "Added" in out.getvalue()
    repl._sources_changed()
    index = LocalIndex(index_path(repl.settings), repl.settings)
    hits = index.search("Eiffel Tower visit booked", [normalize_folder(str(one))], 5)
    assert [h.title for h in hits] == ["trip.md"]  # a one-file source: labelled by its name, not "."
    assert index.load(hits[0].url).text.startswith("Our visit to the Eiffel Tower")
    hits = index.search("2026 budget euros", [normalize_folder(str(tree))], 5)
    assert [h.title for h in hits] == ["budget.txt"]
    lines = remove_sources([str(one)], repl.settings)
    assert lines == [f"Removed {normalize_folder(str(one))} (1 files dropped from the index)"]
    assert normalize_folder(str(one)) not in configured_sources()


def test_a_missing_path_or_a_file_we_cannot_read_is_refused_and_nothing_is_added(clean_env, tree):
    repl, out = make()
    assert not add_sources(repl.out, [str(tree / "photo.jpg"), str(tree / "budget.txt")], repl.settings)
    assert not add_sources(repl.out, [str(tree / "gone.md")], repl.settings)
    assert configured_sources() == []
    text = out.getvalue()
    assert "Cannot read this kind of file" in text and "photo.jpg" in text and "Not found" in text


def test_add_and_remove_are_commands_only_with_paths_that_exist(tree, clean_env):
    spaced = tree / "my notes"
    spaced.mkdir()
    assert parse_command("add") == ("add", []) and parse_command("remove") == ("remove", [])
    assert parse_command(f"add {tree / 'budget.txt'}") == ("add", [str(tree / "budget.txt")])
    assert parse_command(f"add {spaced}") == ("add", [str(spaced)])  # one path with a space, unquoted
    assert parse_command(f'add "{spaced}" {tree / "Agenda.md"}') == ("add", [str(spaced), str(tree / "Agenda.md")])
    assert parse_command(f"add '{spaced}'") == ("add", [str(spaced)])
    assert parse_command("add salt to the soup") is None  # a question
    assert parse_command("remove the stain from a shirt") is None
    assert split_paths(str(tree / "gone"), known=[str(tree / "gone")]) == [str(tree / "gone")]  # a saved one, missing now


def test_the_console_adds_with_paths_and_the_picker_needs_a_terminal(clean_env, tree):
    repl, out = make()
    repl.handle(f"add {tree / 'budget.txt'}")
    assert repl.settings.folders == [normalize_folder(str(tree / "budget.txt"))]
    repl.handle("add")  # not a terminal here
    assert "the picker needs a terminal" in out.getvalue()
    repl.handle(f"remove {tree / 'budget.txt'}")
    assert repl.settings.folders == [] and "Removed" in out.getvalue()


def test_a_session_list_of_folders_follows_add_and_remove(clean_env, tree):
    repl, _ = make()
    repl.apply("folders", [str(tree / "notes")])  # as `retriever --folder` sets it
    repl.handle(f"add {tree / 'budget.txt'}")
    assert repl.settings.folders == [normalize_folder(str(p)) for p in (tree / "notes", tree / "budget.txt")]
    repl.handle(f"remove {tree / 'notes'}")
    assert repl.settings.folders == [normalize_folder(str(tree / "budget.txt"))]


def test_adding_while_sources_is_web_says_files_are_not_searched(clean_env, tree):
    repl, out = make()
    repl.apply("sources", "web")
    repl.handle(f"add {tree / 'budget.txt'}")
    assert "sources is web, so your files are not searched" in out.getvalue()


def test_the_menu_row_opens_the_picker_and_removes_a_source(clean_env, tree):
    from retriever.menu import Menu

    repl, _ = make()
    repl.handle(f"add {tree / 'budget.txt'}")
    m = Menu(repl)
    m.cursor = next(i for i, row in enumerate(m.rows) if row.key == "folders")
    buffer = io.StringIO()
    Console(file=buffer, width=120, color_system=None).print(m.view())
    assert "your files" in buffer.getvalue() and "1 added" in buffer.getvalue()
    m.press("enter")
    assert m.choices(m.rows[m.cursor]) == ["add files or folders", normalize_folder(str(tree / "budget.txt"))]
    m.press("down")
    m.press("enter")  # stops searching it
    assert repl.settings.folders == [] and configured_sources() == [] and "Removed" in m.status[0][0]
    m.press("enter")  # add files or folders
    assert m.done and m.outcome == ("browse",)


def test_retriever_add_alone_is_a_command_and_takes_files(tree, clean_env):
    from retriever.cli import is_command

    assert is_command(["add"]) and is_command(["add", str(tree / "budget.txt")])
    assert not is_command(["add", "salt", "to", "soup"])


def test_html_files_trafilatura_cannot_parse_are_indexed_by_their_text_and_log_nothing(clean_env, tmp_path, caplog):
    import logging

    from retriever.local import read_file

    caplog.set_level(logging.DEBUG)
    folder = tmp_path / "saved"
    folder.mkdir()
    (folder / "note.html").write_text("<p>Short note about the 2026 budget.</p>", encoding="utf-8")
    (folder / "shell.htm").write_text("<script>var a = 1;</script>", encoding="utf-8")
    (folder / "page.html").write_text("<html><body><div>Hi</div></body></html>", encoding="utf-8")
    note = read_file(folder / "note.html", (folder / "note.html").read_bytes(), 10)
    assert note.text == "Short note about the 2026 budget."  # trafilatura alone returned nothing for it
    assert read_file(folder / "page.html", (folder / "page.html").read_bytes(), 10).text == "Hi"
    repl, out = make()
    assert add_sources(repl.out, [str(folder)], repl.settings)
    assert not [r for r in caplog.records if r.name.startswith("trafilatura") and r.levelno >= logging.WARNING]
    text = " ".join(out.getvalue().split())  # lines wrap at the console's width
    assert "1 with no text (a scanned PDF needs OCR" in text and "no text in" in text and "shell.htm" in text

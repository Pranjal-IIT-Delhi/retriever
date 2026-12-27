import pytest

from retriever import doctor
from retriever.endpoint import NoModelServer


@pytest.fixture(autouse=True)
def no_browser_started(monkeypatch):
    async def works():
        return "Brave 1.0"

    monkeypatch.setattr(doctor, "browser_available", lambda: True)
    monkeypatch.setattr(doctor, "browser_works", works)


@pytest.mark.asyncio
async def test_doctor_reports_each_part_with_fixes(settings, monkeypatch, tmp_path):
    monkeypatch.setenv("RETRIEVER_CONFIG_DIR", str(tmp_path))

    async def no_model(settings, http):
        raise NoModelServer("No language model found.\n  * Local and free: install Ollama")

    async def fake_ddgs(ctx, query, limit):
        return []

    async def no_page(ctx, url, title):
        return None

    monkeypatch.setattr(doctor, "resolve_endpoint", no_model)
    monkeypatch.setitem(doctor.PROVIDERS, "ddgs", fake_ddgs)
    monkeypatch.setattr(doctor, "fetch_document", no_page)

    checks = {c.name: c for c in await doctor.run_checks(settings)}
    assert checks["Model"].status == "fail" and "Ollama" in checks["Model"].fix
    assert "Structured output" not in checks  # skipped without a model
    assert checks["Search: ddgs"].status == "warn"
    assert checks["Reading pages"].status == "fail"
    assert checks["Config file"].detail.startswith("none yet")
    assert checks["Wikimedia contact"].status == "warn" and "RETRIEVER_WIKIMEDIA_CONTACT" in checks["Wikimedia contact"].fix
    assert doctor.print_checks(list(checks.values())) is False


async def test_reranker_check_loads_the_onnx_model_once_ahead_of_the_first_run(settings, monkeypatch):
    from retriever import cross_encoder, doctor

    settings.rerank, settings.page_rerank = "onnx", "onnx"
    monkeypatch.setattr(cross_encoder, "load_cross_encoder", lambda *a: object())
    ok = await doctor._reranker_check(settings)
    assert ok.status == "ok" and f"ms-marco-MiniLM-L6-v2@{settings.rerank_onnx_model.partition('@')[2]}/onnx/model_q" in ok.detail
    monkeypatch.setattr(cross_encoder, "load_cross_encoder", lambda *a: None)
    missing = await doctor._reranker_check(settings)
    assert missing.status == "warn" and "keep the search and keyword order" in missing.fix
    settings.rerank, settings.page_rerank = "off", "off"
    assert (await doctor._reranker_check(settings)).detail == "off"


def test_the_default_reranker_is_the_small_onnx_model_for_pages_and_passages():
    from retriever.config import Settings

    s = Settings(_env_file=None)
    assert (s.rerank, s.page_rerank, s.page_rerank_candidates) == ("onnx", "onnx", 20)
    assert s.rerank_onnx_model.startswith("cross-encoder/ms-marco-MiniLM-L6-v2@")
    assert s.rerank_onnx_file in ("onnx/model_quint8_avx2.onnx", "onnx/model_qint8_arm64.onnx")
    assert (s.rerank_query, s.passage_titles, s.reference_lists, s.second_rerank) == ("question", True, "below3", "off")


@pytest.mark.asyncio
async def test_doctor_shows_the_user_agent_wikimedia_is_sent_once_a_contact_is_set(settings, monkeypatch, tmp_path):
    monkeypatch.setenv("RETRIEVER_CONFIG_DIR", str(tmp_path))

    async def no_model(settings, http):
        raise NoModelServer("No language model found.")

    async def no_hits(ctx, query, limit):
        return []

    async def no_page(ctx, url, title):
        return None

    monkeypatch.setattr(doctor, "resolve_endpoint", no_model)
    for name in doctor.PROVIDERS:
        monkeypatch.setitem(doctor.PROVIDERS, name, no_hits)
    monkeypatch.setattr(doctor, "fetch_document", no_page)
    settings.wikimedia_contact = "me@example.org"
    checks = {c.name: c for c in await doctor.run_checks(settings)}
    assert checks["Wikimedia contact"].status == "ok"
    assert checks["Wikimedia contact"].detail.startswith("retriever-bot/") and "(me@example.org; " in checks["Wikimedia contact"].detail


@pytest.mark.asyncio
async def test_the_browser_check_says_what_starts_not_what_is_installed(monkeypatch):
    """playwright was updated and its browser was not: doctor said "installed" and every page failed."""
    assert (await doctor._browser_check()).status == "ok"

    async def none():
        return ""

    monkeypatch.setattr(doctor, "browser_works", none)
    check = await doctor._browser_check()
    assert check.status == "warn" and check.detail == "none could be started" and "Brave" in check.fix
    monkeypatch.setattr(doctor, "browser_available", lambda: False)
    assert (await doctor._browser_check()).detail == "not installed"

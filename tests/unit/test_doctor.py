import pytest

from retriever import doctor
from retriever.endpoint import NoModelServer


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
    assert doctor.print_checks(list(checks.values())) is False

import httpx
import pytest
import respx

from retriever.endpoint import NoModelServer, choose_model, resolve_endpoint

OLLAMA = "http://localhost:11434/v1/models"
LMSTUDIO = "http://localhost:1234/v1/models"


def models(*ids):
    return httpx.Response(200, json={"object": "list", "data": [{"id": i} for i in ids]})


def no_local_servers(router, except_=()):
    for url in (OLLAMA, LMSTUDIO, "http://localhost:8080/v1/models", "http://localhost:8000/v1/models"):
        if url not in except_:
            router.get(url).mock(side_effect=httpx.ConnectError("refused"))


def test_choose_model_skips_embedding_models():
    assert choose_model(["nomic-embed-text:latest", "qwen2.5:7b-instruct"]) == "qwen2.5:7b-instruct"
    assert choose_model(["bge-m3", "all-minilm"]) is None


@pytest.mark.asyncio
async def test_configured_url_and_model_need_no_network(settings):
    settings.llm_base_url, settings.llm_model = "https://openrouter.ai/api/v1/", "some/model"
    ep = await resolve_endpoint(settings)
    assert (ep.base_url, ep.model, ep.source) == ("https://openrouter.ai/api/v1", "some/model", "configured")


@pytest.mark.asyncio
@respx.mock
async def test_detects_ollama_and_its_first_chat_model(settings):
    no_local_servers(respx, except_=(OLLAMA,))
    respx.get(OLLAMA).mock(return_value=models("nomic-embed-text", "llama3.1:8b"))
    ep = await resolve_endpoint(settings)
    assert ep.base_url == "http://localhost:11434/v1"
    assert ep.model == "llama3.1:8b"
    assert ep.source == "detected Ollama"


@pytest.mark.asyncio
@respx.mock
async def test_configured_url_without_model_lists_models(settings):
    settings.llm_base_url = "http://gpu-box:8000/v1"
    respx.get("http://gpu-box:8000/v1/models").mock(return_value=models("Qwen/Qwen2.5-14B-Instruct"))
    ep = await resolve_endpoint(settings)
    assert ep.model == "Qwen/Qwen2.5-14B-Instruct"


@pytest.mark.asyncio
@respx.mock
async def test_running_server_without_chat_model_says_what_to_pull(settings):
    no_local_servers(respx, except_=(OLLAMA,))
    respx.get(OLLAMA).mock(return_value=models("nomic-embed-text"))
    with pytest.raises(NoModelServer, match="ollama pull"):
        await resolve_endpoint(settings)


@pytest.mark.asyncio
@respx.mock
async def test_nothing_running_explains_both_options(settings):
    no_local_servers(respx)
    with pytest.raises(NoModelServer) as err:
        await resolve_endpoint(settings)
    assert "Ollama" in str(err.value) and "retriever setup" in str(err.value)


@pytest.mark.asyncio
@respx.mock
async def test_unreachable_configured_server(settings):
    settings.llm_base_url = "http://gpu-box:8000/v1"
    respx.get("http://gpu-box:8000/v1/models").mock(return_value=httpx.Response(404))
    with pytest.raises(NoModelServer, match="Could not reach"):
        await resolve_endpoint(settings)


def test_model_limits_reads_the_names_servers_use():
    from retriever.endpoint import model_limits

    assert model_limits({"id": "a", "context_window": 131072, "max_completion_tokens": 32768}) == "131k context · 32k reply"
    assert model_limits({"id": "b", "context_length": 8192}) == "8k context"
    assert model_limits({"id": "c", "top_provider": {"context_length": 200000, "max_completion_tokens": 4096}}) == (
        "200k context · 4k reply")
    assert model_limits({"id": "d", "max_model_len": 512}) == "512 context"
    assert model_limits({"id": "e"}) == ""


@pytest.mark.asyncio
@respx.mock
async def test_list_model_details_sends_the_key_and_keeps_chat_models():
    from retriever.endpoint import list_model_details

    route = respx.get("https://api.example.com/v1/models").mock(return_value=httpx.Response(200, json={"data": [
        {"id": "zeta-chat", "context_window": 32768}, {"id": "nomic-embed-text"}, {"id": "Alpha-8b"}]}))
    found = await list_model_details("https://api.example.com/v1/", "sk-test")
    assert found == [("Alpha-8b", ""), ("zeta-chat", "32k context")]
    assert route.calls[0].request.headers["Authorization"] == "Bearer sk-test"
    respx.get("https://down.example.com/v1/models").mock(side_effect=httpx.ConnectError("refused"))
    assert await list_model_details("https://down.example.com/v1", "") is None

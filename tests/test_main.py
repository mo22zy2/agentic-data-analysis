import asyncio
import json
from collections.abc import AsyncIterator
from pathlib import Path

import httpx
import pytest

import agent.agent as agent_module
import agent.main as main
from agent.contracts import AgentReply, AgentRequest
from agent.errors import ErrorCode, ServiceError

FIXTURES = Path(__file__).parent.parent / "fixtures"


def _load(name: str) -> dict[str, object]:
    data: dict[str, object] = json.loads((FIXTURES / name).read_text(encoding="utf-8"))
    return data


@pytest.fixture
async def client() -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=main.app, raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as http_client:
        yield http_client


async def _ok_run(request: AgentRequest) -> AgentReply:
    return AgentReply.model_validate(_load("ok.json"))


async def test_health(client: httpx.AsyncClient) -> None:
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_analyze_returns_agent_reply(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(agent_module, "run", _ok_run)
    response = await client.post("/analyze", json=_load("request_employees.json"))
    assert response.status_code == 200
    assert AgentReply.model_validate(response.json()).status == "ok"


async def test_invalid_request_is_bad_request_without_details(
    client: httpx.AsyncClient,
) -> None:
    payload = _load("request_employees.json")
    payload["row_count"] = -1
    payload["unexpected"] = "CANARY_9f3a@x.com"
    response = await client.post("/analyze", json=payload)
    assert response.status_code == 400
    assert response.json() == {"error": "bad_request"}
    assert "CANARY" not in response.text
    assert "row_count" not in response.text


@pytest.mark.parametrize(
    ("code", "status"),
    [("validation_failed", 422), ("invalid_reply", 502)],
)
async def test_service_error_mapping(
    client: httpx.AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
    code: ErrorCode,
    status: int,
) -> None:
    async def _raise(request: AgentRequest) -> AgentReply:
        raise ServiceError(code)

    monkeypatch.setattr(agent_module, "run", _raise)
    response = await client.post("/analyze", json=_load("request_employees.json"))
    assert response.status_code == status
    assert response.json() == {"error": code}


async def test_timeout_is_llm_timeout(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def _slow(request: AgentRequest) -> AgentReply:
        await asyncio.sleep(10)
        return AgentReply(status="clarify", clarification="too slow")

    monkeypatch.setattr(agent_module, "run", _slow)
    monkeypatch.setattr(main, "AGENT_TIMEOUT_SECONDS", 0.01)
    response = await client.post("/analyze", json=_load("request_employees.json"))
    assert response.status_code == 504
    assert response.json() == {"error": "llm_timeout"}


async def test_unexpected_error_hides_details(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def _boom(request: AgentRequest) -> AgentReply:
        raise RuntimeError("CANARY_9f3a@x.com")

    monkeypatch.setattr(agent_module, "run", _boom)
    response = await client.post("/analyze", json=_load("request_employees.json"))
    assert response.status_code == 500
    assert response.json() == {"error": "internal"}
    assert "CANARY" not in response.text


async def test_stub_agent_is_static() -> None:
    request = AgentRequest.model_validate(_load("request_employees.json"))
    reply = await agent_module.run(request)
    assert reply.status == "clarify"


async def test_pii_question_is_rejected(client: httpx.AsyncClient) -> None:
    payload = _load("request_employees.json")
    payload["question"] = "contact CANARY_9f3a@x.com"
    response = await client.post("/analyze", json=payload)
    assert response.status_code == 400
    assert response.json() == {"error": "bad_request"}
    assert "CANARY" not in response.text

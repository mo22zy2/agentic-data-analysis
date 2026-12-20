import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from agent.contracts import AgentReply, AgentRequest, Column

FIXTURES = Path(__file__).parent.parent / "fixtures"


def _load(name: str) -> dict[str, object]:
    data: dict[str, object] = json.loads((FIXTURES / name).read_text(encoding="utf-8"))
    return data


def test_request_fixture_is_valid() -> None:
    request = AgentRequest.model_validate(_load("request_employees.json"))
    assert request.row_count == 1000
    assert [column.name for column in request.columns] == [
        "department",
        "col_001",
        "col_002",
        "col_003",
    ]


def test_ok_fixture_is_valid() -> None:
    reply = AgentReply.model_validate(_load("ok.json"))
    assert reply.status == "ok"
    assert reply.code is not None


def test_clarify_fixture_is_valid() -> None:
    reply = AgentReply.model_validate(_load("clarify.json"))
    assert reply.status == "clarify"
    assert reply.clarification is not None


def test_error_fixture_is_not_an_agent_reply() -> None:
    with pytest.raises(ValidationError):
        AgentReply.model_validate(_load("error.json"))


def test_request_extra_field_rejected() -> None:
    payload = AgentRequest.model_validate(_load("request_employees.json")).model_dump()
    payload["metadata"] = {}
    with pytest.raises(ValidationError):
        AgentRequest.model_validate(payload)


def test_reply_extra_field_rejected() -> None:
    payload = AgentReply.model_validate(_load("ok.json")).model_dump()
    payload["reason"] = "model said so"
    with pytest.raises(ValidationError):
        AgentReply.model_validate(payload)


@pytest.mark.parametrize("name", ["col.1", "col/1", "a" * 65, "اسم\u202e", ""])
def test_bad_column_name_rejected(name: str) -> None:
    with pytest.raises(ValidationError):
        Column(name=name, dtype="object")


@pytest.mark.parametrize("name", ["col_001", "المبلغ", "sales rep", "sales-rep_2"])
def test_good_column_name_accepted(name: str) -> None:
    assert Column(name=name, dtype="object").name == name


@pytest.mark.parametrize("dtype", ["int32", "string", "datetime64[us]"])
def test_unknown_dtype_rejected(dtype: str) -> None:
    with pytest.raises(ValidationError):
        Column(name="col_001", dtype=dtype)


@pytest.mark.parametrize("role", ["password", "unknown"])
def test_unknown_role_rejected(role: str) -> None:
    with pytest.raises(ValidationError):
        Column(name="col_001", dtype="object", role=role)


def test_duplicate_column_names_rejected() -> None:
    request = AgentRequest.model_validate(_load("request_employees.json"))
    payload = request.model_dump()
    payload["columns"] = [request.columns[0].model_dump(), request.columns[0].model_dump()]
    with pytest.raises(ValidationError):
        AgentRequest.model_validate(payload)


@pytest.mark.parametrize("question", ["", "   ", "x" * 2001])
def test_bad_question_rejected(question: str) -> None:
    request = AgentRequest.model_validate(_load("request_employees.json"))
    with pytest.raises(ValidationError):
        AgentRequest.model_validate({**request.model_dump(), "question": question})


def test_ok_without_code_rejected() -> None:
    with pytest.raises(ValidationError):
        AgentReply(status="ok", code=None, columns_used=["department"])


def test_ok_with_clarification_rejected() -> None:
    with pytest.raises(ValidationError):
        AgentReply(status="ok", code="result = df", clarification="Which column?")


def test_clarify_with_code_rejected() -> None:
    with pytest.raises(ValidationError):
        AgentReply(status="clarify", code="result = df", clarification="Which column?")


def test_clarify_with_columns_used_rejected() -> None:
    with pytest.raises(ValidationError):
        AgentReply(status="clarify", columns_used=["department"], clarification="Which column?")


def test_clarify_without_clarification_rejected() -> None:
    with pytest.raises(ValidationError):
        AgentReply(status="clarify", clarification=None)


def test_duplicate_columns_used_rejected() -> None:
    with pytest.raises(ValidationError):
        AgentReply(status="ok", code="result = df", columns_used=["department", "department"])

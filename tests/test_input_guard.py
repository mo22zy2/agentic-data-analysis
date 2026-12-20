import pytest

from agent.errors import ServiceError
from agent.input_guard import check_question


@pytest.mark.parametrize(
    "question",
    [
        "what is the email of user@example.com",
        "sales contact CANARY_9f3a@x.com last month",
        "email me at user.name+tag@sub.example.co",
        "call 01012345678",
        "call +20 101 234 5678",
        "phone 0020-101-234-5678",
        "whatsapp +1 415 555 2671",
        "national id 29801011234567",
        "id 298 010 112 345 67",
        "mobile ٠١٠١٢٣٤٥٦٧٨",
        "id ٢٩٨٠١٠١١٢٣٤٥٦٧",
        "mixed id ٢٩801011234567",
        "bidi CA\u202eANARY@x.com",
        "zero\u200bwidth user@x.com",
        "fullwidth \uff10\uff11\uff10\uff11\uff12\uff13\uff14\uff15\uff16\uff17\uff18",
    ],
)
def test_pii_rejected(question: str) -> None:
    with pytest.raises(ServiceError):
        check_question(question)


@pytest.mark.parametrize(
    "question",
    [
        "what is the average salary per department",
        "show orders in 2026",
        "top 10 customers",
        "col_001 vs col_002",
        "calculate 1234567890 * 2",
        "id 1234567890123",
        "id 123456789012345",
        "date 2026-01-15 at 10:30",
        "sum of 2024 2025 2026",
        "المبلغ الإجمالي لكل منطقة",
        "",
        "a" * 2000,
    ],
)
def test_non_pii_accepted(question: str) -> None:
    check_question(question)


def test_error_does_not_echo_input() -> None:
    value = "CANARY_9f3a@x.com"
    with pytest.raises(ServiceError) as excinfo:
        check_question(f"contact {value}")
    assert value not in str(excinfo.value)
    assert value not in repr(excinfo.value)

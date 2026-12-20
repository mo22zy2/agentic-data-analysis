"""Service errors with a stable code and HTTP status.

The HTTP body is always the envelope {"error": "<code>"}; messages, stack
traces, and request data never leave the service.
"""

from typing import Literal

ErrorCode = Literal[
    "bad_request",
    "validation_failed",
    "invalid_reply",
    "llm_timeout",
    "internal",
]

ERROR_STATUS: dict[ErrorCode, int] = {
    "bad_request": 400,
    "validation_failed": 422,
    "invalid_reply": 502,
    "llm_timeout": 504,
    "internal": 500,
}


class ServiceError(Exception):
    """An error the HTTP layer maps to ``{"error": code}`` with ``status``."""

    def __init__(self, code: ErrorCode) -> None:
        super().__init__(code)
        self.code = code
        self.status = ERROR_STATUS[code]

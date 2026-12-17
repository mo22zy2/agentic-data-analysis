from pydantic import BaseModel
from typing import Any

class AgentRequest(BaseModel):
    question: str
    metadata: dict[str, Any]

    
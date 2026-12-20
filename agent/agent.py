"""Agent entrypoint.

Temporary stub for T1: replaced by the generate -> validate -> repair loop in
T6. It must stay static: never derive its reply from request data.
"""

from agent.contracts import AgentReply, AgentRequest


async def run(request: AgentRequest) -> AgentReply:
    """Return a static reply until the real agent loop lands (T6)."""
    return AgentReply(status="clarify", clarification="Agent not implemented yet")

"""FastAPI entrypoint for the Agent service."""

import asyncio
from typing import Final

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

import agent.agent as agent_module
from agent.contracts import AgentReply, AgentRequest
from agent.errors import ServiceError
from agent.input_guard import check_question

AGENT_TIMEOUT_SECONDS: Final = 25.0

app = FastAPI(title="Agentic Data Analysis Agent")


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/analyze", response_model=AgentReply)
async def analyze(request: AgentRequest) -> AgentReply:
    check_question(request.question)
    try:
        async with asyncio.timeout(AGENT_TIMEOUT_SECONDS):
            return await agent_module.run(request)
    except TimeoutError as exc:
        raise ServiceError("llm_timeout") from exc


@app.exception_handler(ServiceError)
async def handle_service_error(request: Request, exc: ServiceError) -> JSONResponse:
    return JSONResponse({"error": exc.code}, status_code=exc.status)


@app.exception_handler(RequestValidationError)
async def handle_request_validation(request: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse({"error": "bad_request"}, status_code=400)


@app.exception_handler(Exception)
async def handle_unexpected(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse({"error": "internal"}, status_code=500)

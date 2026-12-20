# AI Agent Service - Demo Tasks (from scratch)

## 🔒 Decisions (both, 30 min, before any code)
- [ ] Validator = Python module inside the Agent + authoritative copy in the Executor (Core does no validation)
- [ ] Agent runs one internal repair loop (error codes only, no data)
- [ ] Column names and question go to the LLM as JSON data, never interpolated into prompt text
- [ ] Python 3.12, FastAPI, Pydantic v2, pytest, ruff, mypy --strict
- [ ] No direct pushes to main; every merge is a PR reviewed by the other person

## T-1 · Repo setup (YOU, 45 min, blocks everything)
- [ ] Repo + layout: `agent/ tests/ evals/ scripts/ fixtures/`
- [ ] `pyproject.toml` with pinned deps (fastapi, uvicorn, pydantic, pytest, httpx, ruff, mypy, + your LLM SDK)
- [ ] `ruff` + `mypy --strict` + `pytest` run with one command (`make check`)
- [ ] CI (GitHub Actions) running `make check` on every PR
- [ ] `.gitignore` (no `.env`, no CSVs), `.env.example` for the LLM key
- [ ] Push; friend clones and confirms `make check` passes

## T0 · Contracts (YOU, 30 min, blocker)
- [ ] `agent/contracts.py`: Column, AgentRequest, AgentReply (`extra="forbid"`)
- [ ] Name regex uses `\w` instead of `\p{L}`
- [ ] `fixtures/`: ok.json, clarify.json, error.json, request_employees.json
- [ ] `tests/test_contracts.py`: extra field rejected, bad name rejected, `ok` without code rejected
- [ ] Freeze: tag `contracts-v1`, send to friend

## T1 · FastAPI skeleton (FRIEND, after T0)
- [ ] `POST /analyze` + `GET /health`
- [ ] Typed errors: `llm_timeout`, `invalid_reply`, `validation_failed`, `bad_request`, `internal`
- [ ] Timeout around `agent.run`
- [ ] No stack traces in responses
- [ ] Stubs `agent.run` until T6 lands

## T2 · Input defense (FRIEND, after T1)
- [ ] Reject question with email / phone / 14-digit ID (normalize Arabic-Indic digits first)
- [ ] Dtype whitelist
- [ ] Never echo the matched value in errors
- [ ] Negative tests for every pattern

## T3 · Validator (YOU, after T0, highest risk)
- [ ] FIRST: `tests/test_validator.py` with 1 valid + 15 malicious snippets (spec 5.3 + read_csv, `__class__`, getattr, px.data, query, lambda, comprehension, import, to_csv, column-name injection)
- [ ] `validate(code, schema_names, columns_used) -> list[str]` (pure function)
- [ ] AST node allowlist, attr/name bans, `result` required
- [ ] String constants must be schema names or a small allowlist
- [ ] Limits: code size, node count, depth (iterative walk, no recursion)
- [ ] All tests green

## T4 · LLM client (YOU, after T0, parallel with T5)
- [ ] `generate(system, user_json) -> AgentReply`
- [ ] Provider JSON-schema / structured output, `temperature=0`, `max_tokens`
- [ ] No regex parsing of replies
- [ ] No prompt/response logging

## T5 · System prompt (YOU, parallel with T4)
- [ ] Names `df`, `pd`, `px`; no imports
- [ ] Explicit forbidden constructs + allowed alternatives (named aggregation)
- [ ] Clarify rule: one question only
- [ ] Roles are the only meaning of `col_00X`; no guessing
- [ ] 4-6 few-shot examples on synthetic schemas

## T6 · `agent.run` + repair loop (YOU, after T3 + T4 + T5)
- [ ] `async def run(req) -> AgentReply`
- [ ] generate -> validate -> on failure, one retry with error codes only
- [ ] Second failure -> raise `validation_failed`
- [ ] Tests with a fake LLM client (no network in tests)

## T7 · Logging + canary (FRIEND, can start with T1)
- [ ] Middleware logs only: ts, path, status, duration_ms, sha256(body)[:12], validation result
- [ ] Disable uvicorn access-log body output
- [ ] Test: `CANARY_9f3a@x.com` absent from ALL captured logs, including 400/500 paths
- [ ] Script: grep repo for `print(` and `logger.*(payload|body|req|question)`

## T8 · Eval harness (FRIEND builds data + runner, YOU review adversarial set)
- [ ] 3 synthetic masked schemas + CSVs: employees, sales, students
- [ ] 25-30 normal questions with expected columns
- [ ] Adversarial set (code strings + injection questions)
- [ ] `run_eval.py`: valid-rate, schema-correct-rate, execution-success; prints failing code
- [ ] Targets: valid-rate >= 90% normal, 100% rejection malicious

## T9 · Docker + mock Core (FRIEND, last)
- [ ] Dockerfile: python:3.12-slim, non-root, pinned deps
- [ ] `scripts/mock_core.sh` sending the spec 5.1 payload
- [ ] `tests/test_contract.py` against the running container
- [ ] Full demo run: employees.csv scenario
# Agentic Data Analysis

Privacy-preserving data analysis MVP: a user uploads a CSV, asks a question in natural language, and gets back tables and charts. The AI Agent never sees the CSV rows, the original sensitive column names, or the name mapping, only masked metadata and the rewritten question.

**Status:** early scaffold. The repository currently contains the project layout, the Agent service skeleton, and the tooling/CI. The contracts, validator, LLM client, and agent loop are tracked in [`require.md`](require.md) and are not implemented yet.

## Architecture (MVP design)

Three zones, three trust levels:

| Zone | Tech | Sees CSV? | Network |
| --- | --- | --- | --- |
| Core service (UI, orchestration, masking, mapping) | ASP.NET Core | File on disk only | Local |
| Agent service (question + masked metadata -> code) | Python / FastAPI | **Never** | Outbound to LLM |
| Executor (profiling + running code) | Python in Docker | Yes (read-only mount) | **None** |

The name mapping lives only in the Core service. Metadata is computed by the Executor with pandas, so it matches the engine that runs the code.

## Privacy invariants

1. Raw data, previews, results, charts, and reports never leave the device. Only sanitized/masked metadata may be sent.
2. The LLM is untrusted. Generated code is validated (AST allowlist) and executed only in a sandbox with no network access.
3. The cloud has no authority to run commands locally; local policy is authoritative.
4. Errors and feedback sent to the cloud are sanitized.
5. Agent and Core communicate through a strict typed JSON contract. No silent contract changes.
6. Arabic and English work end to end (mixed-language column names, bidi text, RTL reports, Unicode normalization).

See [`Privacy-Preserving AI Data Analysis – MVP Demo.md`](Privacy-Preserving%20AI%20Data%20Analysis%20–%20MVP%20Demo.md) for the full requirements.

## Repository layout

```
agent/      Agent service (FastAPI): main, contracts, validator, LLM client, prompts, agent loop
tests/      Unit, contract, and security tests
evals/      Synthetic schemas, questions, and the eval runner
scripts/    Helper scripts (mock Core, logging checks, data generation)
fixtures/   Contract fixtures (ok / clarify / error requests)
```

## Development

Requires Python 3.12 and [conda](https://docs.conda.io/).

```bash
conda activate grad
make install    # pip install -e ".[dev]"
make check      # ruff + ruff format --check + mypy --strict + pytest
```

Run the service skeleton:

```bash
uvicorn agent.main:app --reload
```

Configuration comes from `.env` (copy `.env.example`); the file is git-ignored and must only hold local values.

## Contributing

- Every change goes through a pull request reviewed by a second person; no direct pushes to `main`.
- `contracts.py` is frozen: contract changes are reviewed before implementation.
- `make check` must pass locally and in CI before review.

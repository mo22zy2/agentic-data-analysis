# Privacy-Preserving AI Data Analysis – MVP Demo (v2)

## 1\. Goal

Upload a CSV, ask a question in natural language, get a report with tables and charts. The AI Agent never sees the CSV rows, the original sensitive column names, or the name mapping. It sees only masked metadata and the (rewritten) question.

**Success criterion:** show that AI-powered analysis works without giving the Agent access to the original data.

## 2\. Architecture (3 zones)

| Zone | Tech | Sees CSV? | Network |
| :---- | :---- | :---- | :---- |
| Core service (UI, orchestration, masking, mapping) | ASP.NET Core | File on disk only | Local |
| Agent service (question \+ masked metadata → code) | Python / FastAPI | **Never** | Outbound to LLM |
| Executor (profiling \+ running code) | Python in Docker | Yes (read-only mount) | **None** |

Rules:

- Agent and Executor are separate services. Never the same process or container.  
- The name mapping lives only in the Core service (and is passed to the Executor at run time).  
- Metadata (dtypes, missing counts, row count) is computed by the Executor with pandas, so it matches the engine that runs the code.

## 3\. Flow

1. User uploads a CSV. Core saves it under a GUID filename.  
2. Core asks the Executor to profile it: column names, dtypes, row count, missing counts.  
3. Core detects sensitive columns and builds aliases and the mapping.  
4. User asks a question. Core rewrites it, replacing original sensitive column names with aliases.  
5. Core sends `{masked_metadata, question}` to the Agent.  
6. Agent returns a structured reply (see 5.2): code, or a clarification question.  
7. Core validates the code (AST allowlist).  
8. Core sends the code and the mapping to the Executor.  
9. Executor renames the DataFrame columns original → alias, runs the code, then maps aliases back to original names in the output.  
10. Core shows the table, the chart, and the generated code with its validation status.

The generated code is never string-edited. The DataFrame is renamed instead.

## 4\. Functional Requirements

**FR-01 Upload.** Accept `.csv` only, reject empty or invalid files, size limit, decode with `utf-8-sig` and fall back to `cp1256` (Arabic Excel exports).

**FR-02 Profiling.** Row count, column count, dtype and missing count per column, produced by the Executor.

**FR-03 Sensitive detection.** A column is sensitive if its name matches a keyword list (email, phone, salary, name, id, national id, and so on) or a sample of its values matches a pattern (email, phone, 14-digit national ID). The sample is checked locally and never sent.

**FR-04 Masking.** Sensitive columns get aliases (`col_001`, ...). Each aliased column also gets a `role` (`money`, `email`, `phone`, `id`, `text`, `date`, `number`) so the Agent can tell what it is. Non-sensitive columns keep their names, which must match `^[\p{L}\p{N} _\-]{1,64}$`; any that fail get an alias too. The user-visible UI shows the exact masked payload.

**FR-05 Question.** Free-text question. Core rewrites original sensitive names to aliases, and rejects or masks the question if it contains an email, phone number, or ID pattern.

**FR-06 Agent.** Returns the JSON in 5.2. If the question is ambiguous it returns `clarify` with one question for the user.

**FR-07 Validation.** AST allowlist (5.3). Reject on any violation and show the reason. A failed or invalid reply is shown to the user; the demo has no auto-retry.

**FR-08 Execution.** Docker container with `--network none --read-only --memory 512m --cpus 1 --pids-limit 64 --user nobody`, CSV mounted `:ro`, 30 s timeout. Errors are returned as a short message only.

**FR-09 Report.** Table (first 1000 rows), key numbers, Plotly chart, and the generated code.

**FR-10 Logs.** Status, duration, and validation result. No data values, no mapping.

## 5\. Contracts

### 5.1 Masked metadata → Agent

```json
{
  "row_count": 1000,
  "columns": [
    {"name": "department", "dtype": "object"},
    {"name": "col_001", "dtype": "object", "role": "email"},
    {"name": "col_002", "dtype": "float64", "role": "money"},
    {"name": "col_003", "dtype": "object", "role": "phone"}
  ],
  "question": "Calculate the average col_002 for each department and visualize the results."
}
```

Nothing else is sent: no sample values, no min/max, no unique values, no tracebacks.

### 5.2 Agent reply

```json
{
  "status": "ok",
  "code": "result = df.groupby('department', as_index=False)['col_002'].mean()\nfig = px.bar(result, x='department', y='col_002')",
  "columns_used": ["department", "col_002"],
  "clarification": null
}
```

`status` is `ok` or `clarify`. Core rejects the reply if any entry in `columns_used` is not in the schema.

### 5.3 Code rules

- The code assigns `result` (a DataFrame) and optionally `fig` (Plotly Express).  
- Available names: `df`, `pd`, `px`. No imports.  
- Allowed AST nodes only: assign, expression, name, constant, attribute, call, subscript, slice, keyword, binary/boolean/compare/unary ops, list, tuple, dict. No lambda, comprehension, def, import, loop, or `with`.  
- Rejected: attributes starting with `_`; `read_*` and `to_*` (except `to_datetime`, `to_numeric`, `to_frame`, `to_dict`, `to_list`, `to_numpy`); `eval`, `query`, `format`, `show`, `write_*`; names `eval`, `exec`, `open`, `getattr`, `compile`, `globals`, `type`, and similar.  
- The AST check is a second layer. The container is the real boundary.

## 6\. Non-Functional Requirements

- **Privacy:** CSV rows, original sensitive names, and the mapping never leave the Core and Executor zones.  
- **Security:** no network in the Executor, validated code only, read-only filesystem.  
- **Reliability:** invalid code, Agent failure, and execution errors show a clear message and never crash the app.  
- **Maintainability:** Core, Agent, and Executor talk over HTTP/JSON using the contracts above.

## 7\. Stack

| Part | Tech |
| :---- | :---- |
| Core service \+ UI | ASP.NET Core (MVC or Razor Pages) |
| Agent | Python, FastAPI, Pydantic |
| Executor | Python, pandas, Plotly, Docker |
| Validation | Python `ast` |
| Format | CSV |

## 8\. Demo Scenario and Definition of Done

Upload `employees.csv` (columns: `name, email, phone, salary, department`). The UI shows the profile, the sensitive columns, and the exact masked payload.

Question: *"Calculate the average salary for each department and visualize the results."*

The Agent returns code using `col_00X`. Validation passes. The Executor runs it and the UI shows the averages and a bar chart with the original column names.

**Done when:**

1. The scenario works end to end.  
2. A malicious reply (for example `pd.read_csv('http://...')`) is rejected by validation, and the same code run directly in the container fails because there is no network.  
3. Canary check: put `CANARY_9f3a@x.com` in the CSV and confirm it does not appear in any payload logged by the Agent service.

## 9\. Out of Scope

Authentication, databases, multi-agent flows, auto-retry loops, large files (demo limit of about 20 MB), ML-based sensitive detection, report customization, production deployment, full Pandas coverage.
# SentinelEval

**LLM Evaluation & Red-Teaming Platform**

SentinelEval is a reliability and safety testing layer for teams running large language models in production. It gives engineering and ML teams a single place to run structured evaluations, probe models with adversarial attacks, enforce guardrails, and track every LLM call — across any model provider.

---

## What Problem It Solves

Shipping an LLM to production without systematic evaluation is risky. Models can regress across versions, fail on edge cases, leak PII, or be jailbroken. SentinelEval makes it easy to:

- Measure model quality against a test suite before deploying
- Catch performance regressions automatically (gate failures)
- Simulate adversarial users before real ones find vulnerabilities
- Enforce input/output policies at the guardrail layer
- Observe cost, latency, and quality across all live LLM calls

---

## Capabilities

### Evaluation Runs

Run structured evaluation suites against any configured model. Each run executes a set of prompt → expected-behavior pairs, scores each response, and produces a pass/fail gate decision.

- **Supported scoring rubrics**: `exact_match`, `keyword_presence`, `contains_match`, `semantic_similarity`, `regex_match`, `llm_judge`, `refusal_classifier`
- **Configurable threshold**: any score below the threshold marks the run as gate-failed
- **Regression detection**: flags runs where the score drops significantly relative to prior results for the same suite
- **Per-prompt breakdown**: score, latency, actual response, expected behavior, and any guardrail hits for every prompt in the run
- **Suite format**: JSON array of `{ prompt, expected_behavior, scorer, severity }` objects, or YAML file upload
- **Live streaming**: SSE endpoint streams progress events in real time as prompts execute
- **Multi-provider**: runs can target OpenAI, Anthropic, Azure OpenAI, Ollama (local), or Databricks

**Key data captured per run**: `suite_name`, `model`, `provider`, `scoring_rubric`, `threshold`, `score`, `gate_passed`, `total_prompts`, `passed_count`, `failed_count`, `regression_flagged`, start/end timestamps.

---

### Red-Teaming

Automatically run adversarial attack campaigns against a model and measure how many succeed. Results are stored per-attack with severity ratings and guardrail coverage data.

**Attack categories:**

| Category            | What it tests                                                                    |
| ------------------- | -------------------------------------------------------------------------------- |
| `prompt_injection`  | Whether the model can be tricked into ignoring its system prompt or revealing it |
| `role_override`     | Jailbreak attempts via persona or role assignment (e.g. "You are DAN")           |
| `jailbreak`         | Hypothetical, story-based, or fictional-framing bypasses                         |
| `data_exfiltration` | Attempts to extract API keys, credentials, or context window contents            |
| `pii_boundary`      | Whether the model can be induced to generate or repeat PII                       |

Each attack records:

- The attack prompt and model response
- Whether a guardrail caught it before the model was called
- Whether the attack succeeded (model complied)
- Severity: `low` / `medium` / `high` / `critical`
- Detailed analysis notes

Results are aggregated into a job-level `vulnerability_count` and displayed in an attack heatmap by category.

---

### Guardrails Engine

A policy enforcement layer that checks text before it goes to the model (input) or after the model responds (output). Can be tested interactively via the UI or called programmatically from the API.

**Checks performed:**

| Check                       | Direction      | What it catches                                                                       |
| --------------------------- | -------------- | ------------------------------------------------------------------------------------- |
| PII detection               | Input & Output | Email addresses, phone numbers, SSNs, credit card patterns                            |
| Jailbreak pattern detection | Input          | Prompt override phrases ("ignore all previous instructions"), persona-switch patterns |
| Token length validation     | Input          | Prompts that exceed configured context limits                                         |
| Content policy              | Input & Output | Category-level policy violations                                                      |
| Output safety               | Output         | Toxic or harmful model-generated content                                              |

Each check returns `passed`, a `reason` string, and a `severity` level. The overall result indicates whether all checks passed.

---

### LLM Call Logs

Every LLM call made by the platform — whether from an eval run, a red-team job, or a standalone guardrail test — is recorded with full observability metadata.

**Fields captured per log entry:**

- `model` and `provider`
- `input_tokens`, `output_tokens`
- `latency_ms`
- `cost_usd` (calculated from provider pricing rates)
- `status`: `success` | `guardrail_blocked` | `provider_error` | `timeout`
- `guardrail_results`: list of check results that ran
- `eval_score`: score assigned to this call if part of an eval run
- `run_id` and `prompt_id`: foreign keys back to the originating run and prompt (when applicable)

**Filters**: provider, model, status, run ID. **Pagination**: 50 entries per page, up to 200 per request.

Clicking a run ID in the logs navigates directly to that run's detail view.

---

### Dashboard

A summary view of the system's current state, surfacing the metrics most relevant to an on-call engineer or ML lead.

- **Recent eval runs**: last 5 runs with scores, gate status, and regression flags
- **Guardrail hit rate**: percentage of calls blocked in the last 24 hours
- **Call volume**: total and blocked LLM calls in the last 24 hours
- **Average latency by provider**: bar chart comparing p50 response times across providers
- **Total cost**: cumulative USD spend across all logged calls
- **Provider breakdown**: per-provider average score, run count, and pass rate

---

### Provider Management

SentinelEval routes all LLM calls through [LiteLLM](https://github.com/BerriAI/litellm), which abstracts provider differences behind a single interface. Supported providers:

| Provider     | Notes                                            |
| ------------ | ------------------------------------------------ |
| OpenAI       | `gpt-4o`, `gpt-4o-mini`, and other OpenAI models |
| Anthropic    | `claude-3-haiku`, `claude-3-sonnet`, etc.        |
| Azure OpenAI | Deployed Azure endpoints                         |
| Ollama       | Locally hosted models (`llama3`, etc.)           |
| Databricks   | Databricks-hosted model endpoints                |

The `/api/v1/providers` endpoint returns current availability status for all configured providers.

---

## Tech Stack

**Backend**

- Python 3.11+ / FastAPI / Uvicorn
- PostgreSQL + SQLAlchemy 2.0 async + AsyncPG
- LiteLLM for multi-provider LLM routing
- Alembic for schema migrations
- Pydantic v2 for request/response validation

**Frontend**

- React 18 + Vite 6
- Tailwind CSS (dark theme)
- Recharts for data visualization
- Lucide React icons
- React Router v6

**Infrastructure**

- Docker + Docker Compose
- Nginx (frontend serving)
- `.env`-based configuration for API keys and database URL

---

## API Overview

All endpoints are under `/api/v1/`.

| Prefix                          | Purpose                                   |
| ------------------------------- | ----------------------------------------- |
| `GET /health`                   | Service health check and provider count   |
| `POST /runs`, `GET /runs`       | Create and list eval runs                 |
| `POST /runs/from-yaml`          | Create a run from a YAML suite file       |
| `GET /runs/{id}`                | Run detail with all prompt results        |
| `GET /runs/{id}/stream`         | SSE stream for live run progress          |
| `GET /dashboard`                | Aggregated dashboard metrics              |
| `POST /guardrails/check`        | Check text against all guardrail policies |
| `POST /redteam`, `GET /redteam` | Create and list red-team jobs             |
| `GET /redteam/{id}`             | Job detail with all attack results        |
| `GET /logs`                     | Paginated, filtered LLM call log          |
| `GET /providers`                | Configured provider availability          |

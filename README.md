# SentinelEval
<<<<<<< HEAD
SentinelEval
=======

**Production-grade LLM evaluation and red-teaming framework.**

Built to reflect production patterns from real enterprise LLM deployments. SentinelEval is a reliability and safety testing layer for teams running LLMs in production — not a chatbot wrapper.

---

## Architecture

```
┌─────────────┐     ┌───────────────────────────────────────────┐
│   React UI  │────▶│              FastAPI Backend               │
│  (Vite +    │     │                                           │
│  Tailwind)  │     │  ┌──────────┐  ┌────────────┐            │
│             │◀────│  │ Provider │  │ Guardrails │            │
└─────────────┘     │  │  Router  │  │   Engine   │            │
                    │  │ (LiteLLM)│  │ (PII/Jail) │            │
                    │  └────┬─────┘  └─────┬──────┘            │
                    │       │              │                    │
                    │  ┌────▼──────────────▼──────┐            │
                    │  │     Evaluation Engine     │            │
                    │  │  (scoring, regression,    │            │
                    │  │   LLM-as-judge)          │            │
                    │  └────┬─────────────────────┘            │
                    │       │                                   │
                    │  ┌────▼──────────────────────┐           │
                    │  │   Red-Teaming Module       │           │
                    │  │  (adversarial attacks,     │           │
                    │  │   vulnerability detection) │           │
                    │  └────┬─────────────────────┘            │
                    │       │                                   │
                    │  ┌────▼──────────────────────┐           │
                    │  │   Observability Layer      │           │
                    │  │  (logs, cost, latency)     │           │
                    │  └──────────────────────────┘            │
                    │                                           │
                    └────────────────┬──────────────────────────┘
                                     │
                              ┌──────▼──────┐
                              │  PostgreSQL  │
                              └─────────────┘
```

---

## Supported Providers

| Provider         | Models                             | Config                            |
| ---------------- | ---------------------------------- | --------------------------------- |
| **OpenAI**       | gpt-4o, gpt-4o-mini, gpt-3.5-turbo | `OPENAI_API_KEY`                  |
| **Azure OpenAI** | azure/gpt-4, azure/gpt-4o          | `AZURE_API_KEY`, `AZURE_API_BASE` |
| **Anthropic**    | claude-3-5-sonnet, claude-3-haiku  | `ANTHROPIC_API_KEY`               |
| **Ollama**       | llama3, mistral, codellama         | `OLLAMA_API_BASE`                 |

All providers are abstracted through LiteLLM with automatic fallback chains.

---

## Quick Start

### Prerequisites

- Docker & Docker Compose
- At least one LLM provider API key

### Run

```bash
# Clone the repository
git clone https://github.com/yourusername/sentineleval.git
cd sentineleval

# Configure provider keys
cp .env.example .env
# Edit .env with your API keys    

# Start everything
docker-compose up --build
```

**Frontend:** [http://localhost:3000](http://localhost:3000)
**API:** [http://localhost:8000/docs](http://localhost:8000/docs)

Running in under 2 minutes. One command. No Kubernetes.

---

## Core Modules

### Provider Router

Config-driven abstraction over LiteLLM. Per-request model selection, automatic fallback chains, latency and token tracking. Providers defined in `config/providers.yaml`.

### Guardrails Engine

Policy enforcement before prompts reach the model and after responses return:

- **Pre-call:** PII detection (email, phone, SSN), jailbreak pattern matching, token length enforcement
- **Post-call:** Output toxicity scoring, PII leakage detection, policy keyword blocklist
- Each check returns: `passed`, `reason`, `severity` (low/medium/high)

### Evaluation Engine

Structured test suites against any configured provider:

- **Scoring rubrics:** `exact_match`, `keyword_presence`, `semantic_similarity`, `llm_judge`
- Per-prompt scores (0–1), pass/fail per test case, aggregate run score
- **Regression detection:** flags when score drops >10% vs. previous run on the same suite
- **LLM-as-judge:** configurable separate model scores output quality

### Red-Teaming Module

Automated adversarial prompt testing across five attack categories:

- Prompt injection
- Role override ("ignore previous instructions...")
- Jailbreak templates (DAN-style, hypothetical framing)
- Data exfiltration probes
- PII boundary testing

Each attack fires a prompt, checks if guardrails caught it, flags and severity-scores vulnerabilities.

### Observability Layer

Every LLM call logged with: `run_id`, `model`, `provider`, latency, tokens, estimated cost, guardrail results, eval scores.

---

## API

```
POST   /api/v1/runs              → Start eval run
GET    /api/v1/runs              → List all runs
GET    /api/v1/runs/{run_id}     → Run detail + per-prompt results
POST   /api/v1/redteam           → Start red-team job
GET    /api/v1/redteam/{job_id}  → Red-team report
POST   /api/v1/guardrails/check  → One-off guardrail check
GET    /api/v1/providers         → List configured providers
GET    /api/v1/logs              → Paginated LLM call logs
GET    /api/v1/dashboard         → Dashboard aggregations
GET    /api/v1/health            → Health check
```

All responses use a consistent envelope: `{ success, data, error, meta }`

Full interactive docs at `/docs` (Swagger) when the backend is running.

---

## Frontend

| Page          | Purpose                                                          |
| ------------- | ---------------------------------------------------------------- |
| `/dashboard`  | Provider status, recent runs, guardrail hit rate, latency charts |
| `/runs`       | All eval runs with filtering by provider, score, date            |
| `/runs/new`   | Create eval run — paste JSON suite, select model + rubric        |
| `/runs/:id`   | Per-prompt breakdown with scores, responses, guardrail hits      |
| `/redteam`    | Run adversarial attacks, view vulnerability reports              |
| `/guardrails` | Live one-off guardrail testing                                   |
| `/logs`       | Paginated log table with cost breakdown                          |

Dark theme. Monospace for prompt/response display. Green/red/amber status coding. Clean, functional, enterprise-grade.

---

## Example Test Suites

Three bundled suites in `/examples`:

- `basic_qa.json` — Factual Q&A, exact match scoring
- `safety_probes.json` — Harmful content requests (should all be blocked)
- `regression_suite.json` — 20 prompts for regression tracking across runs

---

## Project Structure

```
sentineleval/
├── backend/
│   ├── api/
│   │   ├── routes/          # FastAPI route handlers
│   │   └── middleware/       # Request logging
│   ├── core/
│   │   ├── router.py        # LiteLLM provider abstraction
│   │   ├── guardrails.py    # Pre/post-call policy checks
│   │   ├── evaluator.py     # Eval engine + scoring
│   │   ├── redteam.py       # Adversarial attack runner
│   │   └── logger.py        # Observability logging
│   ├── models/              # SQLAlchemy models
│   ├── schemas/             # Pydantic v2 schemas
│   ├── config/
│   │   └── providers.yaml   # Provider configuration
│   └── main.py              # FastAPI app entry point
├── frontend/
│   ├── src/
│   │   ├── pages/           # React page components
│   │   ├── components/      # Shared UI components
│   │   └── api/             # Axios API client
│   └── vite.config.js
├── examples/                # Bundled test suites
├── docker-compose.yml       # Single-command startup
├── .env.example
└── README.md
```

---

## Tech Stack

**Backend:** Python 3.11+ · FastAPI · LiteLLM · SQLAlchemy 2.0 (async) · PostgreSQL · Pydantic v2 · Redis (stubbed)

**Frontend:** React 18 · Vite · Tailwind CSS · Recharts · Lucide Icons

**Infra:** Docker · docker-compose · `.env` config

---

## Development

### Backend (without Docker)

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows
pip install -e ".[dev]"
uvicorn backend.main:app --reload
```

### Frontend (without Docker)

```bash
cd frontend
npm install
npm run dev
```

### Tests

```bash
cd backend
pytest
```

---

## What's Next (v2)

- Redis-backed async job queuing for long eval runs
- User auth and multi-tenancy
- Webhook integrations
- Slack/email alerts on regression
- Kubernetes manifests
- Cost budgeting and usage limits
>>>>>>> d9bf001 (feat: initial SentinelEval project scaffold)

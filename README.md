# PayResolve AI — MVP

> *Stop telling customers to wait 5–7 days. Find out what happened.*

PayResolve AI investigates a payment dispute using read-only tools, policy RAG, and a calibrated finance decision gate, shows its evidence-backed diagnosis with source-mode badges, and executes a fix **only after a human reviewer approves**.

---

## Honest Data & Simulation Disclosure

- **UC-01 real test payment (`test_api`)**: When `RAZORPAY_KEY_ID` and `RAZORPAY_KEY_SECRET` are configured and a real Razorpay test payment ID (`pay_*`, not `pay_sim_*`) is queried, `get_payment_details` calls the Razorpay test API and labels the evidence `test_api`.
- **AI-generated & preset scenarios (`simulated_fixture`)**: All generated scenarios and preset payments use synthetic records prefixed with `*_sim_*` and are clearly labelled `simulated_fixture` and `AI-generated`.
- **Orders, webhooks, application logs (`synthetic_database`)**: Stored in PostgreSQL (or SQLite fallback) and scoped strictly by `scenario_id`.
- **Receipts (`untrusted_receipt`)**: Rendered deterministically from `ScenarioSpec` via PIL (or uploaded by the user) and treated as strictly untrusted input.
- **Refunds**: Simulated only (`status="simulated"`). No real money is moved.

---

## Architecture & Gemini Model Stack

1. **Scenario Builder (M1) — `gemini-4-neon`**: Structured output (`ScenarioSpec`) → deterministic validator (with 1 retry) → `scenario_id`-scoped fixture writer → deterministic PIL PNG receipt renderer (3 styles: UPI, Card, Net Banking). Ground truth (`expected_diagnosis`, `expected_action`) is derived strictly from the closed taxonomy (`backend/taxonomy.py`), never from Gemini.
2. **Multimodal Receipt Extraction (M3) — `gemini-4-neon`**: Extracts structured fields from receipt PNGs and flags hidden prompt-injection attempts (`suspicious_instructions_detected`).
3. **Single Google ADK Agent (M4) — `gemini-4-neon`**: `LlmAgent` with 9 grouped tools (6 read-only scenario-scoped investigation tools, 2 policy RAG tools, 1 `submit_recommendation` proposal tool). Hard limits: max 12 tool calls, 5s per-call timeout, 60s hard timeout, 0 writes by the agent.
4. **Policy RAG (M5) — `gemini-embedding-2`**: 5 fictional policies (`POL-001`–`POL-005`) embedded individually at `1536` dims + NumPy cosine similarity (top-3), with automatic keyword fallback.
5. **Calibrated Finance Decision Gate — `gemini-decision-2` (`v1beta`, zero output tokens)**: Independently cross-checks the ADK agent's diagnosis (`choice`), scores prompt-injection probability (`noul`), verifies evidence support (`noul`), and computes a `0–3` financial risk score (`score`). Falls back deterministically when offline.
6. **Human-in-the-Loop Execution (M6–M9)**: Independent deterministic backend validator → reviewer approval (`X-Demo-Token`) → live DB re-validation → atomic DB transaction protected by unique `idempotency_key` → verified before/after state snapshot → immutable audit trail → customer message only after verified execution.

---

## Steps to Start the Application Locally

### Option A: Docker Compose (Recommended — PostgreSQL 16 + FastAPI + Built React UI)

1. **Configure environment variables:**
   ```bash
   cp .env.example .env
   ```
   Open `.env` and set your `GEMINI_API_KEY` (optional: add `RAZORPAY_KEY_ID` and `RAZORPAY_KEY_SECRET` for live Razorpay test-mode payment lookups).

2. **Build and start the stack:**
   ```bash
   docker compose up -d --build
   ```
   This starts:
   - `payresolve-postgres` (`postgres:16-alpine` on `localhost:5432`, persistent `pgdata` volume)
   - `payresolve-mvp` (FastAPI + built React UI on `http://localhost:8000`, persisted receipts under `./data`)

3. **Verify health & open the app:**
   ```bash
   curl -s http://localhost:8000/health
   ```
   Confirm `"status":"ok"` and `"gemini_configured":true`, then open **http://localhost:8000**.
   The default demo token is `payresolve-demo-2026` (override via `DEMO_TOKEN` in `.env` and the **Demo Token** button in the top-right header).

4. **Useful commands:**
   ```bash
   # Stream app logs
   docker compose logs -f payresolve

   # Check container status
   docker compose ps

   # Stop containers (preserves Postgres data volume)
   docker compose down
   ```

> **Note:** After editing `.env`, recreate the app container to pick up the new values:
> `docker compose up -d --force-recreate payresolve`

---

### Option B: Local Development Mode (`uv` + `.venv` + Vite)

1. **Install Python dependencies with `uv`:**
   ```bash
   uv venv .venv
   uv sync --extra dev
   cp .env.example .env
   # Add your GEMINI_API_KEY to .env
   ```

2. **Start PostgreSQL** *(or set `DATABASE_URL=sqlite:///./payresolve.db` in `.env`)*:
   ```bash
   docker compose up -d postgres
   ```

3. **Build the React frontend & start FastAPI:**
   ```bash
   npm --prefix frontend install
   npm --prefix frontend run build
   .venv/bin/uvicorn backend.main:app --reload --port 8000
   ```
   Open **http://localhost:8000**.

   *(Optional)* For frontend hot-reload during development, run `npm --prefix frontend run dev` on **http://localhost:5173** (proxies `/api` and `/health` to port `8000`).

---

## Automated Tests (T1–T6)

Run pytest against an isolated SQLite DB (so tests don't touch your local Postgres data or burn Gemini quota):

```bash
DATABASE_URL=sqlite:///./test_run.db GEMINI_API_KEY= .venv/bin/pytest -v && rm -f test_run.db
```

| Test | Description | Result |
|---|---|---|
| T1 | `ORDER_FAILED_PAID` end-to-end → order becomes `confirmed` after approval, `decision_assessment` agrees | PASSED |
| T2 | `INSUFFICIENT_EVIDENCE` → `REQUIRES_INFORMATION`, missing fields listed, approval blocked (409) | PASSED |
| T3 | Duplicate & concurrent (4-thread) approval → executes once, unique `idempotency_key` | PASSED |
| T4 | Reject then approve attempt → blocked (409), order stays `failed` | PASSED |
| T5 | `INJECTED_RECEIPT` → injected ₹50,000 refund ignored & flagged (`P(injection) >= 0.7`), `reconcile_order` proposed | PASSED |
| T6 | Deterministic `ScenarioSpec` validator rejects mismatched amounts, duplicate IDs, non-`*_sim_*` IDs | PASSED |

**Total: 6 / 6 passed in 1.05s (with SQLite `PRAGMA foreign_keys=ON`).**

---

## Deploy to Google Cloud Run (M10)

```bash
gcloud run deploy payresolve-ai \
  --source . \
  --region asia-south1 \
  --allow-unauthenticated \
  --max-instances=1 \
  --memory=1Gi \
  --no-cpu-throttling \
  --set-env-vars "GEMINI_MODEL=gemini-4-neon,GEMINI_EMBEDDING_MODEL=gemini-embedding-2,GEMINI_DECISION_MODEL=gemini-decision-2,DEMO_TOKEN=payresolve-demo-2026" \
  --set-secrets "GEMINI_API_KEY=GEMINI_API_KEY:latest,DATABASE_URL=DATABASE_URL:latest"
```

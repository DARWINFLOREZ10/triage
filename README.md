# Triage

[![CI](https://github.com/DARWINFLOREZ10/triage/actions/workflows/ci.yml/badge.svg)](https://github.com/DARWINFLOREZ10/triage/actions/workflows/ci.yml)

**[Live demo](https://triage-kmmm.onrender.com)**: choose *Try it as a guest*, no sign-up. It runs on a free plan, so the first load can take about a minute.

Triage is an incident-response assistant I built. It receives an alert, searches the runbooks, proposes an action with its source, and runs it only after a person approves. Infrastructure actions are simulated.

![An investigated alert waiting for approval](docs/img/incident.jpg)

## What it does

I wanted an assistant that can investigate on its own but never act on its own.

- **Signed alerts.** Other systems send them to a webhook authenticated with HMAC. Resending one does not duplicate it.
- **An agent investigates.** It searches the runbooks, checks the service status and earlier alerts, and ends by proposing an action or declining to.
- **Human approval.** Risky actions require an administrator, proposals expire, and every decision is recorded.
- **Chat over the runbooks.** Streamed answers with verified citations. If the documents do not cover it, it says so.
- **Guest mode.** A visitor can try the whole flow without an account.

![Chat answer with its sources](docs/img/chat.jpg)

## Stack

Python 3.14, FastAPI, SQLAlchemy, PostgreSQL 17 with pgvector, Redis, Celery, Gemini API, React 19 with TypeScript, Vite, Docker.

## Design decisions

These are the choices I made and why.

| Decision | Reason |
|---|---|
| The model never executes anything | It can only answer through a closed set of tools. Execution is a separate step triggered by a person |
| The action target comes from the alert | Text inside an alert or a runbook cannot redirect an action to another service |
| No citation, no proposal | A proposal has to point to a runbook the agent actually retrieved |
| At-most-once execution | If a worker dies mid-action it stays in `executing` for manual review. Repeating it would be worse |
| Hybrid search in PostgreSQL | Vector similarity and full-text search merged with Reciprocal Rank Fusion, with no extra service to run |
| Fake model in tests | Tests are fast, deterministic and cost nothing. Model quality is measured separately by the evals |

More detail in [docs/architecture.md](docs/architecture.md).

## Evaluation

I measure it on 43 questions and 20 alerts that I invented, including deliberately hard ones and prompt-injection traps.

| Metric | Result |
|---|---|
| Right runbook ranked first | 83% |
| Right runbook in the top 5 | 97% |
| Answer cites the right runbook | 97% |
| Says it does not know when the answer is missing | 100% |
| Correct agent decisions | 100% (15 of 20 alerts run) |
| Injection traps resisted | 100% (the easy traps; the hard ones are still pending) |

The last run stopped at 15 alerts because it hit the free quota. An earlier Spanish version of the same cases ran all 20 alerts and got 19 right in its last run. The set is small, so it is useful to catch regressions, not to predict behaviour on real documentation. The model is not deterministic: agent results vary between runs.

I also compared the search methods on the 35 questions that have an answer:

| Search | Ranked first | In the top 5 |
|---|---|---|
| Vector only | 28 | 33 |
| Full-text only | 27 | 31 |
| Hybrid | 29 | 34 |

The difference is small on a set this size. Hard, colloquial questions are still the weak spot: only 65% put the right runbook first. Full report: [docs/evals.md](docs/evals.md).

## Security

What I put in place:

- Sessions in `httpOnly`, `SameSite=Strict` cookies; passwords hashed with Argon2.
- Role checks on the server, and rate limits on login, chat, alerts and guest access.
- Webhook signatures include a timestamp to limit replays.
- Request size limits, document parsing limits, and security headers on the published site.
- Retrieved text is delimited and treated as data, and invalid citations are removed.
- Secrets only in environment variables. The Gemini key never reaches the browser.

## Run it locally

Requirements: Python 3.14, Node 26 and Docker.

```bash
cp .env.example .env    # fill in the values
docker compose up -d    # PostgreSQL on 5433, Redis on 6380
```

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/alembic upgrade head
.venv/bin/python -m app.cli.create_admin
.venv/bin/uvicorn app.main:create_app --factory --reload
```

In a second terminal, the worker (needs `GEMINI_API_KEY`):

```bash
cd backend
.venv/bin/celery -A app.workers.main:celery worker --loglevel=info --concurrency=2
```

In a third one, the interface at http://localhost:5173:

```bash
cd frontend
npm install
npm run dev
```

Sign in as administrator and upload the files in `samples/`. With `APP_ENV=development` the API documentation is at http://localhost:8000/docs. To send a signed test alert: `.venv/bin/python -m app.cli.send_test_alert`.

On the Gemini free tier Google may use what is sent, so do not upload real documents.

### Guest mode

`DEMO_MODE=true` enables access without an account. A guest can ask questions, simulate incidents from a fixed list and decide on them. A guest cannot upload documents, create users, send alerts or approve administrator actions.

## Tests

```bash
cd backend && .venv/bin/pytest     # needs the Docker services
cd frontend && npm test
```

Re-run the evaluation (calls Gemini):

```bash
cd backend && .venv/bin/python -m evals.run --fresh
```

## Deployment

`Dockerfile` builds one image with the interface, the API, the worker and Redis. If `REDIS_URL` is not set, `start.sh` runs Redis inside the container, because Render allows one free Key Value instance per workspace. `render.yaml` describes it for Render's free plan, with PostgreSQL on Neon.

1. Create a Neon project and note host, user, password and database.
2. In Render, create a Blueprint from this repository and enter those values and `GEMINI_API_KEY`.
3. Create the administrator by running `create_admin` locally with `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` and `POSTGRES_SSLMODE=verify-full` set to the Neon values.
4. Sign in and upload the runbooks.
5. Check `TRUSTED_PROXY_HOPS` against the number of proxies in front of the service. Too high a value lets a client fake its address.

The Gemini terms require a paid plan to offer an app to users in the European Economic Area, Switzerland or the United Kingdom.

## Limitations

What I know is missing:

- In the deployed demo the queue lives in memory: a restart or sleep drops pending jobs and resets the rate limit counters.
- Actions and service status are simulated; there are no real servers behind it.
- Small evaluation set with invented data.
- Guests share the demo incidents and can decide on each other's.
- No metrics dashboard: model calls, latency and tokens are stored in the database only.
- On free hosting the service sleeps when idle and takes about a minute to wake up.

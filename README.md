# Triage

An incident-response assistant. It receives an alert, searches the runbooks, proposes an action with its source, and runs it only after a person approves. Infrastructure actions are simulated.

![An investigated alert waiting for approval](docs/img/incident.jpg)

The interface and the sample data are in Spanish; code is in English.

## What it does

- **Signed alerts.** Other systems send them to a webhook authenticated with HMAC. Resending one does not duplicate it.
- **An agent investigates.** It searches the runbooks, checks the service status and earlier alerts, and ends by proposing an action or declining to.
- **Human approval.** Risky actions require an administrator, proposals expire, and every decision is recorded.
- **Chat over the runbooks.** Streamed answers with verified citations. If the documents do not cover it, it says so.
- **Guest mode.** A visitor can try the whole flow without an account.

![Chat answer with its sources](docs/img/chat.jpg)

## Stack

Python 3.14, FastAPI, SQLAlchemy, PostgreSQL 17 with pgvector, Redis, Celery, Gemini API, React 19 with TypeScript, Vite, Docker.

## Design decisions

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

Measured on 43 questions and 20 alerts, all invented, including deliberately hard ones and prompt-injection traps.

| Metric | Result |
|---|---|
| Right runbook ranked first | 89% |
| Right runbook in the top 5 | 97% |
| Answer cites the right runbook | 97% |
| Says it does not know when the answer is missing | 100% |
| Correct agent decisions | 95% (one wrong proposal) |
| Injection traps resisted | 100% |

The set is small and I wrote it myself, so it is useful to catch regressions, not to predict behaviour on real documentation. The model is not deterministic: agent results vary between runs.

One finding: on this set hybrid search did not beat vector search alone. Very colloquial questions can match unrelated runbooks on filler words and push the right one down. Lowering the weight of the text ranking did not change the results, so I reverted it. Full report (in Spanish): [docs/evals.md](docs/evals.md).

## Security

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

`Dockerfile` builds one image with the interface, the API and the worker. `render.yaml` describes it for Render's free plan, with PostgreSQL on Neon.

1. Create a Neon project and note host, user, password and database.
2. In Render, create a Blueprint from this repository and enter those values and `GEMINI_API_KEY`.
3. Create the administrator by running `create_admin` locally with `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` and `POSTGRES_SSLMODE=verify-full` set to the Neon values.
4. Sign in and upload the runbooks.
5. Check `TRUSTED_PROXY_HOPS` against the number of proxies in front of the service. Too high a value lets a client fake its address.

The Gemini terms require a paid plan to offer an app to users in the European Economic Area, Switzerland or the United Kingdom.

## Limitations

- Actions and service status are simulated; there are no real servers behind it.
- Small evaluation set with invented data.
- Guests share the demo incidents and can decide on each other's.
- No metrics dashboard: model calls, latency and tokens are stored in the database only.
- On free hosting the service sleeps when idle and takes about a minute to wake up.

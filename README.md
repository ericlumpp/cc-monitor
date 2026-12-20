# cc-monitor

**Know when a Braze Connected Content call starts failing, and who it is hurting.**

Braze does not record Connected Content failures anywhere you can query. A failed call renders as an empty string, the message goes out anyway, and the error is only visible inside the Liquid at send time. `cc-monitor` is a small proof of concept that makes those failures observable: the message reports its own failure to a REST endpoint, the failures are stored, and a check flags spikes, names what the affected users have in common, and posts to Slack.

Add a screenshot of the dashboard banner at docs/dashboard.png, then uncomment:
![Dashboard showing a spike banner, failures per day, and the drill-down table](docs/dashboard.png)
-->

## How it works

```mermaid
flowchart LR
    A["Braze message<br/>Connected Content call"] -->|"call fails, response is empty"| B["Liquid fallback<br/>POST /events"]
    B --> C["FastAPI<br/>auth, size limit, dedupe"]
    C --> D[("Postgres")]
    D --> E["Anomaly check<br/>scripts/check.py"]
    E -->|"spike, once per cooldown"| F["Slack webhook"]
    D --> G["React dashboard"]
```

1. **Report.** The Liquid in a message saves the Connected Content response, and if it came back empty, makes a second Connected Content `POST` to `/events` with the canvas, step, user, endpoint, and the data in play.
2. **Store.** The API checks the Bearer key, rejects oversized payloads, drops duplicates, and writes one row to `cc_events`.
3. **Detect.** `scripts/check.py` compares the last hour to a 23-hour baseline per endpoint and, for a spike, finds the payload values the failing users share.
4. **Alert.** A spike is posted to a Slack incoming webhook, at most once per endpoint per 6 hours.
5. **Explore.** A small React dashboard shows a spike banner, failures per day by endpoint, and the raw failures.

### The Liquid side

```liquid
{% connected_content https://api.example.com/offers :save response %}
{% if response.some_key == nil %}
  {% connected_content https://monitor.example.com/events
       :method post
       :auth_credentials cc_monitor_credential
       :content_type application/json
       :body canvas_id={{canvas.${api_id}}}&step_id={{campaign.${api_id}}}&user_id={{${user_id}}}&endpoint=https://api.example.com/offers
       :save ack %}
{% endif %}
```

The exact test for "the call failed" depends on the endpoint, so pick a field that is always present in a good response. Note that Braze sends every failure report twice, which is why ingest is deduplicated (see below).

## Detection rule

An endpoint is flagged when **both** are true:

- at least 5 failures in the last hour, and
- more than 3x its hourly average over the previous 23 hours.

For a flagged endpoint, a payload key/value (for example `country = DE`) is reported as a common cause when it appears in **at least 60%** of the recent failures **and** at least **2x** its normal share (with a 5% floor on the baseline so rare values do not look infinitely unusual). Example output:

```
CC failure spike: https://api.example.com/offers
  40 failures in the last hour (normal: 2.2/hour)
  88% of failures have country = DE (normally 21%)
```

The thresholds are constants at the top of `app/anomaly.py`.

## API

All routes except `/health` need `Authorization: Bearer <CC_MONITOR_API_KEY>`. If the key is not configured the API refuses everything with 503 (it fails closed).

| Route | Purpose |
|---|---|
| `GET /health` | Liveness, public |
| `POST /events` | Record one failure. 201 `{id}`; 200 `{id, duplicate: true}` for a repeat; 413 if the JSON payload is over 4000 characters |
| `GET /stats/daily?days=` | Failures per day per endpoint (1 to 90 days) |
| `GET /failures?endpoint=&hours=&limit=` | Recent failures, newest first (up to 168 hours, 500 rows) |
| `GET /anomalies` | The same spikes `check.py` finds, as JSON |

**Deduplication.** A failure with the same `canvas_id`, `step_id`, `user_id` and `endpoint` within 30 seconds of an existing one is treated as the same failure. An advisory lock per key keeps two simultaneous requests from both inserting.

## Run it locally

You need Python 3.14 (the version CI uses), Node 22 or newer, and a Postgres database. A free [Neon](https://neon.com) project works well. Docker is optional (`docker-compose.yml` starts a local Postgres).

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate      macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cd frontend && npm install && cd ..
```

Create a `.env` file (it is git-ignored) with:

```
CC_MONITOR_API_KEY=<any long random string>
DATABASE_URL=postgresql://<user>:<password>@<host>/<db>?sslmode=require
TEST_DATABASE_URL=<a second, separate database or Neon branch>
SLACK_WEBHOOK_URL=<optional: a Slack incoming webhook>
```

Load it into your shell, build the schema, and start everything:

```powershell
# Windows PowerShell, from the project root
. .\scripts\load-env.ps1
```

```bash
# macOS/Linux
set -a; source .env; set +a
```

```bash
alembic upgrade head                 # create the tables
uvicorn app.main:app --port 8000     # terminal 1: the API
python -m scripts.simulate           # terminal 2: fake failures, including a spike on /offers
python -m scripts.check              # print (and post) alerts
cd frontend && npm run dev           # terminal 3: dashboard at http://localhost:5173
```

The simulator sends about 100 background failures spread over the last day, then a 40-failure spike on `/offers` that is about 90% `country = DE`. The spike counts as "the last hour" for about an hour, so rerun the simulator if the banner is missing.

`DATABASE_URL` is optional if you use the bundled Docker Postgres. With `SLACK_WEBHOOK_URL` unset, `check.py` only prints.

### Slack alerts and cooldown

`check.py` always prints its alerts. If `SLACK_WEBHOOK_URL` is set it also posts them, once per endpoint per 6 hours (`COOLDOWN_HOURS` in `app/alerts.py`). The last alert time is kept in the `alert_log` table and claimed atomically, and a failed Slack post releases the claim so the next run tries again. Treat the webhook URL like a password: keep it in `.env` or your host's secret store, never in code.

## Tests and CI

```bash
python -m pytest -q
```

The tests refuse to run unless `TEST_DATABASE_URL` is set and differs from `DATABASE_URL`, and they empty the tables before each test, so they can never touch your real data. GitHub Actions (`.github/workflows/ci.yml`) starts a throwaway Postgres, builds the schema from the migrations on an empty database, and runs the suite on every push to `main` and every pull request.

Schema changes go through Alembic: `alembic revision -m "describe change"`, edit the new file in `migrations/versions/`, then `alembic upgrade head`.

## Project layout

```
app/          FastAPI app: routes, auth, models, anomaly rule, Slack alerts
migrations/   Alembic migrations
scripts/      check.py (detect + alert), simulate.py (fake data), load-env.ps1
frontend/     React + TypeScript dashboard (Vite, recharts)
tests/        pytest suite
```

## Known limits of this proof of concept

- **The payload is free-form.** It stores whatever the message sends as "data in play". Send only fields you need to find a common cause (country, plan, platform) and never personal data you would not want in a log.
- **One shared API key.** Fine for a demo; a real rollout should use per-environment secrets and rotation.
- **The check is run by hand.** Nothing schedules `check.py` yet.
- **Not verified:** whether Braze exposes the HTTP status of a failed call through `:save`, and which credential type `:auth_credentials` should use to send a Bearer key. Both need confirming in a real workspace.
- **Volume.** Indexed on `(endpoint, occurred_at)` and fine for a demo. High-traffic sends would want retention and possibly batching.

## Where it could go next

Run `check.py` on a schedule, deploy the API and dashboard on a free tier, skip drafts and test sends, truncate large payloads in the Braze message or at the API, and route alerts through the team's existing monitoring instead of a standalone Slack webhook.

# Final audit

Date: 2026-11-27
Workspace: `D:\Non Academics\Virtual PromptWars\Challenge 6`

This audit records commands actually run and their observed results. It does not claim verification that was not possible.

## Delivered scope

- Backend and frontend source are present.
- Required docs are present: `README.md`, `docs/PLAN.md`, `docs/PROVIDERS.md`, `docs/ARCHITECTURE.md`, `docs/METHODOLOGY.md`, `docs/SECURITY.md`, `docs/TRACEABILITY.md`, `docs/FINAL_AUDIT.md`, `docs/CHANGELOG_AUDIT.md`, `LICENSE`.
- App exposes 12 distinct `/api/v1` paths:
  - `/api/v1/air/forecast`
  - `/api/v1/community/{code}/summary`
  - `/api/v1/health`
  - `/api/v1/households`
  - `/api/v1/households/{household_id}`
  - `/api/v1/households/{household_id}/ask`
  - `/api/v1/households/{household_id}/plan`
  - `/api/v1/households/{household_id}/pledges`
  - `/api/v1/households/{household_id}/simulate`
  - `/api/v1/indoor/audit`
  - `/api/v1/locations/search`
  - `/api/v1/status`
- Source tree size excluding `node_modules`, `dist`, virtualenvs, caches and `.git`: `0.57 MB` across `145` candidate files.

## Backend verification

Executed from `backend`:

| Command | Result |
| --- | --- |
| `python -m pytest -ra` | PASS — `125 passed, 1 skipped in 18.83s` |
| `ruff check .` | PASS — `All checks passed!` |
| `ruff format --check .` | PASS — `84 files already formatted` |
| `mypy app` | PASS — `Success: no issues found in 55 source files` |
| `python -m scripts.smoke_flow` | PASS — full API flow returned HTTP 200/201 for every exercised endpoint |

The one skip is `tests/integration/test_mongo.py:21`: `MONGODB_URI is unset; set it to a disposable MongoDB instance to run this smoke test`.

Smoke flow observed facts:

- `locations`: HTTP 200, `count: 1`.
- `create_household`: HTTP 201 with one-time `token` and `last_seen_at`.
- `forecast`: HTTP 200 with `now_label`, `timezone`, `timezone_abbreviation`, `timezone_defaulted`, `window_label` and `hours`.
- `plan`: HTTP 200, `aqi_window: last 24 h to 15:00 IST`, `10` recommendations, kinds `community`, `commute`, `indoor`, `keep`, `window`, `narration_mode: fallback`.
- `simulate`, `indoor`, `ask`, `pledge` and `community`: all HTTP 200; pledge recorded `true`.
- Providers were mocked with `httpx.MockTransport`; no live provider or credential was used by the smoke script.

## Frontend verification

Executed from `frontend`:

| Command | Result |
| --- | --- |
| `npm run lint` | PASS — ESLint exited cleanly with `--max-warnings 0` |
| `npm run typecheck` | PASS — `tsc --noEmit` |
| `npm test -- --run` | PASS — `8` test files, `26` tests passed, Vitest `5.1.2` |
| `npm run build` | PASS — Vite `6.4.6`, `44` modules transformed, built in `1.16s` |
| `npm audit` | PASS — `found 0 vulnerabilities` |

Final production bundle:

```text
dist/index.html                 0.51 kB │ gzip:  0.32 kB
dist/assets/index-kLc9H9sa.css   4.70 kB │ gzip:  1.69 kB
dist/assets/index-Wb4FR7pG.js  181.27 kB │ gzip: 57.18 kB
```

The plan view includes an accessible modeled-PM2.5 bar visualization and an equivalent hourly table. It shows the top recommendations inline and groups the remainder by kind.

## Repository hygiene

- `Test-Path -LiteralPath ".env"` returned `False`; no `.env` file exists in the workspace.
- Secret-pattern scan for real-looking provider API keys, MongoDB connection URIs with a host, GitHub tokens and Hugging Face tokens across source/config/doc files returned `no matches`.
- Caches, `node_modules`, `dist`, virtualenvs and `.env` are excluded from the tracked candidate set.
- No deployment URL is claimed.
- No remote was configured in this workspace; push is not claimed.
- `make` is not installed in this environment; Makefile syntax was not executed locally. Raw equivalent commands above were run successfully.

## Provider verification status

Verified live on 2026-11-27:

- Open-Meteo Air Quality API: HTTP 200, six hourly pollutant arrays, µg/m³, 72 steps.
- Open-Meteo Forecast API: HTTP 200 for temperature, humidity, wind and boundary-layer variables.
- Open-Meteo Geocoding API: HTTP 200 for Delhi with expected `results[]` fields.
- Exact request URLs, response shape notes, terms and attribution are in `docs/PROVIDERS.md`.

Not verified:

- Groq: `/v1/models` returned `401` without a key. `GROQ_API_KEY` and `GROQ_MODEL` were unset.
- MongoDB Atlas: `MONGODB_URI` was unset; live indexes and TTL were not exercised. Mongo repository unit tests use patched datetime values; the integration smoke test is skipped without a URI.
- OpenAQ: `OPENAQ_API_KEY` was unset; integration remains optional/disabled.
- `COMMUNITY_HMAC_SECRET` was unset; demo mode uses an ephemeral secret.
- Manual browser end-to-end session was not run; frontend tests use mocked `fetch` and jsdom. Axe checks are run with color-contrast disabled in jsdom.

## Requirements outcome

- R1-R9 are mapped to code, UI and tests in `docs/TRACEABILITY.md`.
- Audit improvement items are mapped to fixes and evidence in `docs/CHANGELOG_AUDIT.md`.
- Safety invariants are covered by implementation and tests: no map, no AQI-only dashboard, no invented readings, no medical diagnosis, no generated-number changes, evidence on every recommendation, future-only scheduling, honest commute baselines and thresholded community aggregates.
- The application is ready for static judged review in labeled demo/fallback mode. It is not represented as production-verified with live Groq or MongoDB.

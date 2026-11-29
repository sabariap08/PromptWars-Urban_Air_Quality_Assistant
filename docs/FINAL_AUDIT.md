# Final audit

Date: 2026-11-29
Branch: `main`
Scope: tracked repository files, local gate, configured live providers, deployed-service evidence already collected, and known gaps.

This document records commands actually run and their observed results. It does not claim verification that was not possible.

## Delivered scope

- Backend and frontend source are present and wired together through the generated API contract.
- Documentation is limited to active, non-stale material: `README.md`, `docs/PROVIDERS.md`, `docs/ARCHITECTURE.md`, `docs/METHODOLOGY.md`, `docs/SECURITY.md`, `docs/ACCESSIBILITY.md`, `docs/TRACEABILITY.md`, `docs/FINAL_AUDIT.md`, `docs/samples/plan_ai_example.json` and `LICENSE`.
- The API exposes 13 distinct `/api/v1` paths: `air/forecast`, `community/{code}/summary`, `health`, `households`, `households/{household_id}`, `households/{household_id}/ask`, `households/{household_id}/plan`, `households/{household_id}/pledges`, `households/{household_id}/simulate`, `indoor/audit`, `locations/search`, `profile/parse` and `status`.
- Generated artifacts are marked in `.gitattributes` and documented in `docs/ARCHITECTURE.md`. `frontend/scripts/openapi.json`, `frontend/src/types/api.generated.ts` and `frontend/src/test/fixtures/air_forecast.json` are regenerated, not hand-edited.
- The household bearer token is held in frontend module memory; a full page reload intentionally starts a new session.
- The plan flow is consolidated into `backend/app/services/plan.py`, `plan_context.py`, `plan_assembly.py` and `plan_bundle.py`; every backend function declares at most five parameters.

## Full repository gate

The latest code gate was run from the repository root with the prepared Python 3.12.10 virtual environment:

```powershell
$env:PYTHONWARNINGS = 'ignore'
& "C:\Users\sabar\opencode-workspace\challenge6-audit-venv\Scripts\python.exe" scripts/gate.py
```

All 22 steps passed with `PASS: full repository gate` and `gate_exit=0`. The final post-documentation gate is preserved outside the repository at `opencode-workspace/quality-review/gate-final.log`; the preceding docs/CI gate is preserved at `opencode-workspace/quality-review/gate-after-docs-ci.log`.

| Step | Check | Result |
| --- | --- | --- |
| 1 | Repository size | PASS — within both limits |
| 2 | Backend Ruff check | PASS |
| 3 | Backend Ruff format | PASS — 147 files already formatted |
| 4 | Backend Bandit | PASS |
| 5 | Backend mypy | PASS — 101 source files |
| 6 | Backend architecture tests | PASS |
| 7 | Backend Vulture | PASS |
| 8 | Backend quality audit | PASS — modules ≤200 lines, functions ≤30 lines, `Any` ≤5, public docstrings complete |
| 9 | Backend statement audit | PASS — functions ≤25 statements |
| 10 | Backend Radon complexity | PASS |
| 11 | Backend duplicate-code | PASS |
| 12 | Backend coverage | PASS — 97.06%, above the precisely enforced 96% floor |
| 13 | Backend smoke flow | PASS — `narration_mode: ai`, `ask.mode: ai` |
| 14 | Backend dependency audit | PASS — no known vulnerabilities |
| 15 | Frontend size audit | PASS |
| 16 | Frontend format | PASS |
| 17 | Frontend lint with security plugin | PASS |
| 18 | Frontend typecheck | PASS |
| 19 | Frontend coverage | PASS — 16 files, 61 tests, 85.64% statements, 77.49% branches, 79.51% functions, 86.09% lines |
| 20 | Frontend dependency audit | PASS — 0 vulnerabilities |
| 21 | Frontend build | PASS — 92 modules transformed |
| 22 | Secret scan | PASS — no secret patterns found |

`make gate` and `make audit` call the same script where `make` is available. The gate is the single local enforcement entry point; no pre-commit configuration was added. PowerShell `NativeCommandError` lines caused by `httpx` writing request logs to stderr do not affect the gate result.

## Clean-clone verification

- A clean clone of `main` was created under `opencode-workspace/challenge6-final-clone` after all code and documentation changes.
- No `backend/.env` was present; backend packages came from `backend/requirements.lock.txt`, and frontend packages came from `npm ci`.
- The full 22-step gate passed with `gate_exit=0`; output is preserved at `opencode-workspace/quality-review/gate-final-clean-clone.log`.
- The credential-free smoke flow correctly reported `narration_mode: fallback` and `ask.mode: fallback`; AI narration was verified separately in clean clones with seeded ignored credentials via `opencode-workspace/quality-review/gate-clean-clone-ai.log` and `opencode-workspace/quality-review/gate-final-clean-clone-seeded.log`.

## Backend verification details

- `pytest` under the gate covers unit, API, architecture and integration-style tests against in-memory repositories.
- Backend tests are hermetic: ambient app environment variables are cleared before app imports, settings factories use `Settings(_env_file=None, ...)`, and Mongo integration is opt-in with `RUN_MONGO_INTEGRATION=1` plus `MONGODB_URI`.
- The API smoke flow exercises health, status, locations, household create/read, forecast, plan, simulate, indoor audit, ask, pledge and community summary with mocked Open-Meteo responses.
- Generated request/response types are checked against the frontend fixture by `backend/tests/api/test_frontend_contract.py`.
- Mongo repository behavior includes deterministic duplicate-key coverage in `backend/tests/unit/test_mongo_pledges.py`; long-lived TTL expiry is not waited out.
- The Groq wrapper catches only SDK and timeout failures, emits allowlisted reason codes, and does not wrap programming errors.
- Profile vocabulary and limits are centralized in `backend/app/domain/_profile_values.py`; the API schema facade exposes contracts only.
- Regression tests verify that operator-like values stay values in Mongo filters, community codes reject `$`/`.` characters, and browser responses include strict CSP, `Permissions-Policy` and `frame-ancestors 'none'`.
- LLM plan notes and assistant questions are bounded at 300 characters; plan and assistant routes enforce per-minute and per-day limits using separate trusted-proxy-aware keys.
- The gate uses `--cov-precision=2`, so 95.93% no longer rounds to a passing 96%; `backend/tests/unit/test_mongo_repositories.py` covers client, household, snapshot and narration Mongo paths without credentials.

## Frontend verification details

- Vitest passed 16 test files and 61 tests with v8 coverage thresholds enforced at 85% statements/lines, 75% branches and 75% functions.
- New behavior tests cover assistant answers and failures, simulator validation and results, format fallbacks, endpoint routing, abort handling and non-JSON error responses.
- Session state is in memory only; failed household loads are retryable; typed onboarding validation errors are focused after submit.
- Hidden panels remain mounted so tab changes do not refetch.
- Accessibility tests cover skip link, tab semantics, keyboard navigation, labeled fields, error focus and axe scans with `color-contrast` disabled. Manual browser checks remain listed as unverified.
- Production build output includes `index.html`, a 4.70 kB CSS asset and a 189.00 kB JavaScript asset (59.53 kB gzip).

## Repository hygiene

- A local ignored `backend/.env` supplied demo-mode configuration and provider credentials where needed. No secret value, bearer token, raw Mongo URI or provider response with credentials was printed, copied into source, or committed.
- `scripts/scan_secrets.py`, Bandit, pip-audit, ESLint security rules and npm audit are part of the gate.
- CI installs from `backend/requirements.lock.txt`, runs hermetic checks, and sets `RUN_MONGO_INTEGRATION=0`; it does not start a MongoDB service for the default job.
- Dependabot covers pip, npm and GitHub Actions dependencies.
- `docs/CHANGELOG_AUDIT.md`, `docs/PLAN.md` and `docs/INCIDENT_SAVE_HOUSEHOLD.md` were removed after their durable conclusions were folded into this audit and the active docs.

## Provider verification status

Verified live earlier and consistent with the current implementation:

- Open-Meteo Air Quality, Forecast and Geocoding APIs returned HTTP 200 on 2026-11-27; source URLs and limitations are in `docs/PROVIDERS.md`.
- MongoDB Atlas connection and index creation passed on 2026-11-27 using ignored local configuration; deterministic duplicate-key behavior is covered by tests.
- Groq `/v1/models` returned 200, `qwen/qwen3.8-27b` was present, and direct chat plus app narration and follow-up answers succeeded on 2026-11-28; the latest gate smoke again produced AI narration and AI answers without printing secrets.
- CPCB-style AQI was reviewed against official documents and is always labeled indicative and modeled.

Not verified:

- OpenAQ: optional and disabled; no key was available.
- Long-lived TTL expiry was not waited out.
- Production deployment with all production secrets and an explicit `ALLOWED_ORIGINS` value was not performed after the latest changes.
- GitHub-hosted CI results were not observed from the remote.
- Manual browser and screen-reader sessions were not run.
- The exact exception behind the previously observed deployed 500 responses was not available because Render logs could not be read locally.
- The deployed service was not confirmed to be serving the final local commit.

## Deployed-service incident conclusions

The reported `Save Household and Build Plan` failure was traced to deployed 500 responses being unreadable across origins because generic error responses lacked CORS, security and request-ID headers, plus a cold-start timeout hazard. The fixes are present and covered locally: catch-all JSON errors inside the CORS stack, safe snapshot freshness parsing, a 30-second plan budget below the 45-second frontend deadline, explicit production origins, extended non-production preview origins, and typed frontend timeout errors. Local proxied health, status, save, load, forecast and plan requests succeeded; deployed health cold start took 33.28 seconds and deployed plan/forecast returned `INTERNAL_ERROR` at that time. The deployed build was stale or differently configured then; the exact commit and remote stack trace remain `NOT VERIFIED`.

## Requirements outcome

- R1-R9 are mapped to implementation, UI and tests in `docs/TRACEABILITY.md`.
- Safety invariants are covered by implementation and tests: no map, no AQI-only dashboard, no invented readings, no medical diagnosis, no generated-number changes, evidence on every recommendation, future-only scheduling, honest commute baselines and thresholded community aggregates.
- Local verification is green through the full 22-step gate and a no-secret clean clone.
- Browser, screen-reader, final production-deployment, deployed-commit and remote-CI verification remain explicitly not verified rather than implied.

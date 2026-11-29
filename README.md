# Urban Air Quality Assistant

A full-stack prototype for household decisions during winter smog and urban air pollution. It turns a modeled hourly forecast into ranked, evidence-backed actions for routines, commuting, indoor sources, ventilation timing and community pledges.

The app deliberately avoids the obvious failure modes: it is not a map or AQI-only dashboard, it does not present invented live readings, it does not give medical advice, and it never lets generated text change computed numbers or rankings.

## Status

- Backend: FastAPI, Pydantic v2, strict schemas, pure Python decision engine, in-memory demo repositories, optional MongoDB Atlas repositories, optional Groq narration.
- Frontend: React + TypeScript + Vite, typed API client, accessible forms, plan cards with evidence, simulator, indoor audit, community view and grounded assistant.
- Groq credentials are configured only in ignored `backend/.env`; live narration and the "Why?" answer were verified with `qwen/qwen3.8-27b` on 2026-11-28, and the key is never printed or committed. MongoDB Atlas is configured locally in ignored `backend/.env` and uses the shared `urban_air` database.
- Open-Meteo air quality, forecast and geocoding were verified with live requests on 2026-11-27. MongoDB Atlas connection and indexes were verified on 2026-11-27; Groq models, chat and grounded plan flow were verified on 2026-11-28. See `docs/PROVIDERS.md` and `docs/samples/plan_ai_example.json`.
- Household time is anchored to an IANA timezone (default `Asia/Kolkata`, clearly marked as defaulted). AQI covers the trailing 24 hours ending at the current local hour; planning and ventilation use future local hours only.

## Quick start

Copy the example environment file and edit it if credentials are available. An existing local `backend/.env` is ignored by Git; leave it in place rather than overwriting it:

```powershell
Copy-Item .env.example backend\.env
```

Backend:

```powershell
cd backend
python -m pip install -r requirements.lock.txt
python -m uvicorn app.main:app --reload
```

The backend root redirects to `/docs`; `/api/v1` returns API links; API endpoints are under `/api/v1`.

Frontend, in a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

The frontend calls `/api/v1` on the same origin. Vite proxies `/api` to `http://localhost:8000` in development.

## Commands

From the project root, the single full gate is:

```powershell
python scripts/gate.py
```

If `make` is available, `make gate` or `make audit` runs the same gate. It enforces repository size, backend ruff/mypy/architecture/quality/complexity/duplication/coverage/smoke checks, dependency and secret audits, and frontend size/format/lint/typecheck/coverage/audit/build checks.

Individual targets and raw equivalents:

```powershell
make backend-test                         # cd backend; python -m pytest -q
make backend-lint                         # cd backend; ruff check .; ruff format --check .; python -m bandit -q -r app
make backend-typecheck                    # cd backend; mypy app
make backend-quality                      # cd backend; python -m scripts.audit_quality; python -m scripts.audit_statements; python -m radon cc -n C app; python -m pylint --disable=all --enable=duplicate-code app
make backend-coverage                     # cd backend; python -m pytest -q --cov=app --cov-report=term --cov-fail-under=96
make backend-audit                        # cd backend; python -m pip_audit -r requirements.lock.txt --disable-pip --no-deps --progress-spinner off --timeout 60
make frontend-test                        # cd frontend; npm run test -- --run
make frontend-coverage                    # cd frontend; npm run test:coverage
make frontend-lint                        # cd frontend; npm run lint
make frontend-typecheck                   # cd frontend; npm run typecheck
make frontend-audit                       # cd frontend; npm audit --audit-level=high
make frontend-build                       # cd frontend; npm run build
```

## Code tour

- `backend/app/api/` — FastAPI routers, dependency wiring, bearer-token authorization and rate limits.
- `backend/app/schemas/` — request/response contracts; `frontend/src/types/api.generated.ts` is generated from the same OpenAPI schema.
- `backend/app/domain/` — pure AQI, exposure, commute, planner, recommendation and profile rules; no API or repository imports.
- `backend/app/services/plan.py`, `plan_context.py`, `plan_assembly.py`, `plan_bundle.py` — the four-file plan flow: orchestration, prediction context and LLM options, record assembly, and narration/impact inputs.
- `backend/app/services/llm/` — Groq client, prompt contracts, validation, safe caching and fallback narration.
- `backend/app/repositories/` — in-memory demo stores and optional Mongo-backed stores behind one interface.
- `backend/tests/` — hermetic unit, API, architecture and opt-in Mongo integration tests.
- `frontend/src/features/` — onboarding, plan, simulator, indoor and community views, each with its own hooks/components.
- `frontend/src/api/` — typed endpoint helpers and one request wrapper that owns timeouts, bearer tokens and `ApiError`.
- `scripts/gate.py` — the single 22-step local gate used for backend and frontend verification.

## Three-minute walkthrough

1. Start the backend and frontend with the commands above, then open the frontend at `http://localhost:5173`.
2. Search for Delhi, add one adult member, add one commute routine, fill the indoor source questionnaire, and save the household.
3. Generate a plan. Confirm the context card shows the modeled AQI, explicit horizon and any winter-smog lingering note.
4. Open a recommendation's evidence details, then click "Why this recommendation?" to see a grounded AI or labeled fallback answer.
5. Run the indoor audit and simulator once, add an anonymous pledge with a community code, and inspect the thresholded aggregate.
6. For deterministic intake, call `POST /api/v1/profile/parse` with four free-text fields: `members`, `routines`, `housing`, `location`. It returns either `mode: "parsed"` or `mode: "fallback"` with warnings; see `docs/samples/plan_ai_example.json` for a real AI-grounded plan shape.

## How to use the app

1. Enter a place or search for one, then add household members and daily routines.
2. Add indoor source information and an optional community code.
3. Save the household. The bearer token is shown once and kept only in browser session storage.
4. Review the ranked plan and hourly chart/table. Every card exposes facts, rule ID, sources, provenance, assumptions and confidence.
5. Use the simulator to compare two travel modes for a routine.
6. Run the indoor audit for source fixes and a labeled ventilation heuristic.
7. Record anonymous community pledges and view only thresholded aggregates.
8. Ask follow-up questions. Answers are checked against evidence IDs; medical questions are refused.

## Safety and data rules

- All derived air quality values are labeled `CPCB-style AQI, indicative (modeled)`.
- Exposure, CO2e and indoor scores are illustrative ranges, not measurements.
- Recommendations are ranked by Python. The language model may only narrate validated facts.
- Banned medical and guarantee phrases are rejected by `backend/app/data/banned_claims.json`.
- No indoor AQI is claimed.
- Every plan shows limitations and uncertainty flags in the UI.
- Commute alternatives keep the household's actual current mode as the baseline; avoided CO2e is claimed only when the best alternative is genuinely lower-emission than that mode.
- Recommendation text names the member, activity and local time when it asks someone to move or keep a routine.

## Documentation

- `docs/PROVIDERS.md` — provider verification, source URLs and limitations.
- `docs/ARCHITECTURE.md` — layers, request flow, boundaries and generated artifacts.
- `docs/METHODOLOGY.md` — formulas, assumptions and caveats.
- `docs/SECURITY.md` — secrets, auth, privacy, rate limits and scanners.
- `docs/ACCESSIBILITY.md` — accessibility checklist, automated checks and residual risks.
- `docs/TRACEABILITY.md` — R1-R9 coverage map.
- `docs/FINAL_AUDIT.md` — command evidence and honest verification status.

## Requirement map

| ID | Requirement | Backend | Frontend | Evidence |
| --- | --- | --- | --- | --- |
| R1 | Location and air forecast with provenance, age, timezone and confidence | `app/clients/open_meteo.py`, `app/domain/time_windows.py`, `app/domain/validation.py`, `app/services/air_quality.py`, `app/api/air.py`, `app/api/locations.py` | Onboarding, status banner, forecast chart/table | `tests/unit/test_local_time_window_resolution.py`, `tests/unit/test_validation.py`, `tests/api/test_api_timezone_and_commute.py`, `tests/api/test_frontend_contract.py`, `docs/PROVIDERS.md` |
| R2 | CPCB-style indicative AQI with sub-indices, current-hour window and outlook | `app/domain/aqi.py`, `app/data/cpcb_breakpoints.json`, `app/services/plan.py` | Context metrics | `tests/unit/test_aqi.py`, `tests/unit/test_aqi_outlook_wording.py`, `tests/unit/test_local_time_window_resolution.py`, `docs/METHODOLOGY.md` |
| R3 | Household profile, members, routines, timezone and indoor source inputs, plus deterministic profile parsing | `app/schemas/api/profile.py`, `app/api/profile.py`, `app/domain/profile.py`, `app/api/households.py`, `app/repositories/*` | Onboarding, profile parser API wrapper, in-memory session | `tests/api/test_profile_parse_endpoint.py`, `tests/api/test_api_timezone_and_commute.py`, `tests/api/test_api.py`, frontend onboarding tests |
| R4 | Whole-duration future-only routine shifting with ±30-minute candidates and guard rails | `app/domain/planner/`, `app/domain/exposure.py`, `app/domain/time_windows.py` | Ranked cards | `tests/unit/test_planner.py`, `tests/unit/test_decisions.py`, `tests/unit/test_local_time_window_resolution.py`, `tests/api/test_api.py` |
| R5 | Personalized commute/exercise trade-offs and simulator | `app/domain/commute.py`, `app/data/emission_factors.json`, `app/api/plan.py` | Simulator | `tests/unit/test_exposure_emissions.py`, `tests/unit/test_commute_grounding.py`, `tests/api/test_api_timezone_and_commute.py` |
| R6 | Indoor audit, category-ordered fixes and labeled future ventilation heuristic | `app/domain/indoor.py`, `app/data/indoor_rules.json`, `app/api/indoor.py` | Indoor view and ventilation timing | `tests/unit/test_decisions.py`, `tests/unit/test_indoor_category_ranking.py`, `tests/api/test_api.py` |
| R7 | Evidence-bearing recommendations, honest wording and impact ledger | `app/domain/recommendations.py`, `app/domain/impact.py`, `app/services/plan.py` | Top-six cards, grouped remainder, evidence details, impact ledger | `tests/unit/test_grounded_recommendation_wording.py`, `tests/api/test_api.py`, `PlanView.test.tsx`, `PlanView.contract.test.tsx` |
| R8 | Grounded GenAI narration, safe caching, refusal, fallback and "Why?" flow | `app/services/llm/*`, `app/data/banned_claims.json`, `app/api/plan.py` | Assistant view and "Why this recommendation?" | `tests/unit/test_llm.py`, `tests/unit/test_llm_grounding.py`, `tests/unit/test_llm_retry_safety.py`, `tests/api/test_api.py`, `docs/samples/plan_ai_example.json` |
| R9 | Community pledges with K-anonymity and no individual references | `app/domain/community.py`, `app/services/community.py`, `app/api/community.py`, `app/core/security.py` | Community view | `tests/unit/test_community.py`, `tests/unit/test_token_proxy_rate_limits.py`, `tests/api/test_api.py` |

## Deployment

Deployed backend: `https://promptwars-urban-air-quality-assistant.onrender.com`.

Deployed frontend service: `PromptWars-Urban_Air_Quality_Assistant-1`; expected URL: `https://promptwars-urban-air-quality-assistant-1.onrender.com`.

Production mode requires all secrets listed in `.env.example`, `APP_ENV=production`, Mongo opt-in, and an explicit `ALLOWED_ORIGINS=https://promptwars-urban-air-quality-assistant-1.onrender.com`; wildcard origins are rejected. The frontend build prefers `VITE_API_BASE_URL`, falls back to legacy `VITE_API_URL`, and uses `https://promptwars-urban-air-quality-assistant.onrender.com/api/v1` for the deployed build.

## Troubleshooting

If `Save Household and Build Plan` reports that the service is unreachable, check `GET /api/v1/health` and `GET /api/v1/status`, then inspect the browser response code and `x-request-id`. A structured `504 PLAN_TIME_BUDGET_EXCEEDED` means plan generation exceeded the 30-second backend budget; a `500 INTERNAL_ERROR` now retains CORS, security and request-ID headers so the browser can display the real code. Cold starts can take longer than 30 seconds; the frontend deadline is 45 seconds. Verification and residual deployment gaps are recorded in `docs/FINAL_AUDIT.md`.

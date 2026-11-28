# Urban Air Quality Assistant

A full-stack prototype for household decisions during winter smog and urban air pollution. It turns a modeled hourly forecast into ranked, evidence-backed actions for routines, commuting, indoor sources, ventilation timing and community pledges.

The app deliberately avoids the obvious failure modes: it is not a map or AQI-only dashboard, it does not present invented live readings, it does not give medical advice, and it never lets generated text change computed numbers or rankings.

## Status

- Backend: FastAPI, Pydantic v2, strict schemas, pure Python decision engine, in-memory demo repositories, optional MongoDB Atlas repositories, optional Groq narration.
- Frontend: React + TypeScript + Vite, typed API client, accessible forms, plan cards with evidence, simulator, indoor audit, community view and grounded assistant.
- Groq credentials remain unset, so narration runs in labeled fallback mode. MongoDB Atlas is configured locally in ignored `backend/.env` and uses the shared `urban_air` database.
- Open-Meteo air quality, forecast and geocoding were verified with live requests on 2026-11-27. MongoDB Atlas connection and indexes were verified; Groq was not. See `docs/PROVIDERS.md`.
- Household time is anchored to an IANA timezone (default `Asia/Kolkata`, clearly marked as defaulted). AQI covers the trailing 24 hours ending at the current local hour; planning and ventilation use future local hours only.

## Quick start

Copy the example environment file and edit it if credentials are available. An existing local `backend/.env` is ignored by Git; leave it in place rather than overwriting it:

```powershell
Copy-Item .env.example .env
```

Backend:

```powershell
cd backend
python -m pip install -e ".[dev]"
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

From the project root:

```powershell
make backend-test
make backend-lint
make backend-typecheck
make frontend-test
make frontend-lint
make frontend-typecheck
make frontend-build
make audit
```

Equivalent raw commands:

```powershell
cd backend; python -m pytest -q
cd backend; ruff check .
cd backend; ruff format --check .
cd backend; mypy app
cd frontend; npm run test -- --run
cd frontend; npm run lint
cd frontend; npm run typecheck
cd frontend; npm run build
```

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

- `docs/PLAN.md` — phase plan and scope protection.
- `docs/PROVIDERS.md` — provider verification, source URLs and limitations.
- `docs/ARCHITECTURE.md` — layers, request flow and boundaries.
- `docs/METHODOLOGY.md` — formulas, assumptions and caveats.
- `docs/SECURITY.md` — secrets, auth, privacy and rate limits.
- `docs/TRACEABILITY.md` — R1-R9 coverage map.
- `docs/FINAL_AUDIT.md` — command evidence and honest verification status.
- `docs/CHANGELOG_AUDIT.md` — audit item fixes, failing-first evidence and verification status.

## Deployment

No deployment URL is claimed. Production mode requires all secrets listed in `.env.example` and should be run only after those providers are verified for the target account.

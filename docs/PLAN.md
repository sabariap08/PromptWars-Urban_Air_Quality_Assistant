# Implementation plan

Workspace: `D:\Non Academics\Virtual PromptWars\Challenge 6` (was empty; new project created in place).
Date: 2026-11-27.

## Phases and gates

| Phase | Work | Gate |
| --- | --- | --- |
| 0 | Inspect workspace, verify providers with real requests, record findings in `docs/PROVIDERS.md`, write this plan. | Provider results recorded (done). |
| 1 | Backend foundation: config, app factory, error envelope, logging, rate limit, schemas, repository interfaces + in-memory implementations, `/health`, `/status`. | Pytest passes, app boots. |
| 2 | Data providers: Open-Meteo air/forecast clients, geocoding client, validation/normalization/provenance, two-tier cache and request coalescing. | Mocked tests pass; live call result recorded; demo fallback documented. |
| 3 | Domain engine (pure): AQI, validation, exposure, planner, commute, indoor rules, impact ledger, recommendations, community. | Unit tests pass; layering test passes. |
| 4 | GenAI: Groq wrapper, versioned prompts, strict contracts, grounding, banned claims, fallback, narration cache, assistant. | Failure-path tests pass. |
| 5 | Persistence: Mongo repositories, indexes, TTL, token auth; in-memory demo mode. | In-memory integration tests pass; Atlas connection, indexes and repository smoke verified with ignored local configuration. |
| 6 | Frontend core: typed API layer, onboarding, plan page, status banner, forecast chart with table alternative. | Plan flow exercised against running backend. |
| 7 | Differentiators: simulator, indoor page, assistant, community, methodology. | Each workflow manually exercised and component tests pass. |
| 8 | Hardening: security tests, ruff, mypy, ESLint, TypeScript, accessibility and bundle check. | All commands pass or honest failures recorded. |
| 9 | Full documentation and `docs/FINAL_AUDIT.md` with command evidence. | Audit checklist complete with PASS/FAIL/NOT VERIFIED. |
| 10 | Optional deployment | Not deployed unless a verified URL is obtained. |

## Design decisions

- Python owns every number, ranking and safety judgment. Groq only narrates already validated facts.
- Domain modules take data tables as arguments; JSON loading happens outside the domain so domain has no I/O and can be unit tested.
- Credentials are supplied only through the ignored local `backend/.env`, never through source control. Without them the backend runs in `demo` mode: geocoding and forecast requests are still attempted, but on failure a clearly labeled synthetic sample scenario is used; narration uses the deterministic fallback unless `GROQ_API_KEY` and `GROQ_MODEL` are supplied. MongoDB falls back to in-memory repositories.
- CPCB-style AQI is computed only from normalized Open-Meteo modeled concentrations and is always labeled "indicative (modeled)". It is never called a measurement or an official CPCB observation.
- A household token is generated once and shown once; only its SHA-256 hash is stored. Community pledges use HMAC-SHA256 With a server secret and are only aggregated at K or more distinct contributors.
- Exposure, emissions and indoor benefit scores are illustrative models with published ranges, assumptions and limitations; no absorbed dose or guaranteed health effect is claimed.

## Scope protection

If time runs short: keep location/forecast with provenance, CPCB-style AQI, household profile, plan, indoor fixes, impact ledger, fallback narration, accessible UI, core tests and README. Cut profile parsing, multi-day view, community summary text, deployment and Docker in that order.

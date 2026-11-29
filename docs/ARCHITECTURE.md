# Architecture

## System shape

```text
Browser (React/TypeScript)
  -> typed API client (src/api/client.ts)
  -> FastAPI /api/v1
  -> services (orchestration, caching, narration)
  -> pure domain engine (app/domain)
  -> repositories (in-memory demo or MongoDB Atlas)
  -> Open-Meteo HTTP providers / optional Groq
```

Python owns every number, ranking, threshold, timezone decision and safety check. The React app renders those results and never recalculates exposure, AQI or CO2e.

## Backend layers

| Layer | Location | Responsibility | Must not do |
| --- | --- | --- | --- |
| API | `backend/app/api/` | HTTP routing, auth dependencies, request/response models | Compute domain values |
| Schemas | `backend/app/schemas/api.py` | Strict Pydantic validation, extra fields forbidden | Call services or providers |
| Services | `backend/app/services/` | Forecast loading, caching, plan orchestration, LLM narration, simulator, community | Decide safety rules directly |
| Domain | `backend/app/domain/` | Pure AQI, timezone windows, validation, exposure, planner, commute, indoor, impact, community arithmetic | Import FastAPI, HTTP clients, repositories or services |
| Clients | `backend/app/clients/` | Open-Meteo HTTP calls | Interpret values as measurements |
| Repositories | `backend/app/repositories/` | In-memory and Mongo persistence, indexes, TTL | Rank recommendations |
| Core | `backend/app/core/` | Config, errors, logging, security helpers, rate limiting | Domain logic |

`backend/tests/unit/test_layering.py` fails if a domain module imports an I/O layer.

## Request flow: creating a plan

1. `POST /api/v1/households` validates a strict household body, rounds coordinates, resolves/stores the IANA timezone, generates a 32-byte one-time bearer token and stores only its hash.
2. `POST /api/v1/households/{id}/plan` authenticates the token and calls `PlanService` with the household timezone and current UTC time.
3. `AirQualityService` returns a normalized forecast from cache, MongoDB snapshot or Open-Meteo using the requested timezone. Failures in demo mode use a labeled sample payload; production fails with `PROVIDER_UNAVAILABLE`.
4. `hours_from_payload` and `validate_forecast` reject unusable rows and compute completeness.
5. `compute_cpcb_style_aqi` calculates the worst sub-index from the trailing 24 hours ending at the current local hour and returns a next-24-hour outlook.
6. `plan_routines` evaluates future 30-minute local start candidates over the whole activity duration and measures lead hours from now.
7. `audit_indoor`, `compare_commutes` and `window_scheduler` produce source fixes, personalized mode ranges and a future-only ventilation heuristic.
8. `build_recommendations` attaches evidence, assumptions, member/activity wording and impact ranges, then ranks everything in Python.
9. `NarrationService` either validates a Groq JSON contract or returns the deterministic fallback. Transient failures do not poison the narration cache; the UI shows which mode was used.
10. `PlanService` stores the plan and returns the full evidence-bearing response.

## Caching

- `AsyncTTLCache` provides in-process TTL caching with request coalescing.
- MongoDB snapshots provide a second tier when `MONGODB_URI` is configured.
- Cache keys round coordinates to one decimal place and include the variable set and timezone.
- Narration cache keys include a prompt version, serialized validated bundle and model name. Only successful AI output and deterministic `NO_AI` results are cached.

## Persistence

- If `MONGODB_URI` is configured, `AsyncMongoClient` collections are used for households, air snapshots, plans, pledges and narration cache; otherwise bounded `MemoryRepositories` with LRU eviction are used.
- The ignored local `backend/.env` currently configures the shared `urban_air` database for development; unit/API tests explicitly force in-memory repositories.
- Indexes are created idempotently at startup; pledge uniqueness includes community code, action ID, ISO week and pseudonymous household reference.
- TTL indexes expire snapshots, plans, pledges and narration cache rows using datetime expiry values. Household rows expire after 180 days of inactivity via `last_seen_at`, touched at most once per day.

## Frontend structure

| Area | Location |
| --- | --- |
| API client and error type | `frontend/src/api/client.ts` |
| Shared types | `frontend/src/types/api.ts` |
| In-memory session | `frontend/src/hooks/useSession.ts` |
| Onboarding | `frontend/src/features/onboarding/OnboardingForm.tsx`, `LocationField.tsx`, `MemberEditor.tsx`, `RoutineEditor.tsx`, `HousingFields.tsx`, `useHouseholdDraft.ts`, `validation/validateHouseholdDraft.ts` |
| Plan, hourly chart/table and evidence cards | `frontend/src/features/plan/PlanView.tsx` (top six inline, remainder grouped by kind) |
| Simulator | `frontend/src/features/simulate/SimulatorView.tsx` |
| Indoor audit | `frontend/src/features/indoor/IndoorView.tsx` |
| Community | `frontend/src/features/community/CommunityView.tsx` |
| Assistant | `frontend/src/features/assistant/AssistantView.tsx` |
| Section orchestration | `frontend/src/App.tsx` |

The token is held in module memory, not `sessionStorage` or `localStorage`, and is omitted from household read responses; a full page reload intentionally starts a new session. Panels stay mounted and are hidden rather than unmounted, so tab changes do not refetch data. The typed client prefers `VITE_API_BASE_URL`, falls back to `VITE_API_URL`, aborts requests after 45 seconds, and maps them to `REQUEST_TIMEOUT`.

Unexpected backend exceptions are converted to a JSON `INTERNAL_ERROR` envelope by an error boundary inside the CORS stack, so cross-origin callers receive CORS, security and request-ID headers with the response. Plan generation has a separate 30-second backend budget and returns `504 PLAN_TIME_BUDGET_EXCEEDED` before the frontend 45-second deadline. Mongo clients use configurable server-selection and connect timeouts to bound startup and repository waits.

## Generated artifacts

- `frontend/scripts/openapi.json` and `frontend/src/types/api.generated.ts` are generated from the FastAPI app. Regenerate with `python frontend/scripts/dump_openapi.py` and `npm --prefix frontend run generate:types`; do not edit them manually.
- `frontend/src/test/fixtures/air_forecast.json` is generated from a mocked backend forecast response. Regenerate with `cd backend && python scripts/dump_air_fixture.py`.
- `.gitattributes` marks these files as generated for diffs and language statistics.

## Failure posture

| Failure | Behavior |
| --- | --- |
| Forecast provider down in demo mode | Labeled sample scenario, `demo_data=true` |
| Forecast provider down in production | `503 PROVIDER_UNAVAILABLE` |
| Low completeness or missing AQI | `low_confidence=true`, recommendations downgraded or suppressed |
| Groq key/model missing | Deterministic fallback narration, `mode=fallback`, reason `NO_AI` |
| Groq output violates contract or contains banned phrase | Deterministic fallback with reason code |
| Medical question | `mode=refusal` with evidence IDs empty |
| Rate limit exceeded | Uniform error envelope with code `RATE_LIMITED` |
| Browser request hangs | `AbortController` after 45 seconds, typed `REQUEST_TIMEOUT` error |
| Plan exceeds backend budget | `504 PLAN_TIME_BUDGET_EXCEEDED` with the uniform envelope |
| Unexpected server exception | `500 INTERNAL_ERROR` JSON with CORS, security and request-ID headers |
| Mongo unavailable | Bounded selection/connect timeouts, then demo fallback outside production |
| Invalid timezone | Falls back to `Asia/Kolkata` and returns `timezone_defaulted=true` with a warning |

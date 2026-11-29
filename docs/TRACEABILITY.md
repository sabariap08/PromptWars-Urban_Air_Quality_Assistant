# Requirement traceability (R1-R9)

Requirement labels follow the challenge brief's R1-R9 structure. This map points to the concrete implementation and tests so a reviewer can verify coverage without relying on prose claims.

| ID | Capability | Backend implementation | Frontend implementation | Tests / evidence |
| --- | --- | --- | --- | --- |
| R1 | Location and air forecast with provenance, age, timezone and confidence | `app/clients/open_meteo.py`, `app/domain/time_windows.py`, `app/domain/validation.py`, `app/services/air_quality.py`, `app/api/air.py`, `app/api/locations.py` | `src/features/onboarding/OnboardingForm.tsx`, `src/App.tsx` status banner, `src/features/plan/PlanView.tsx` chart/table | `tests/unit/test_local_time_window_resolution.py`, `tests/unit/test_validation.py`, `tests/api/test_api_timezone_and_commute.py`, `tests/api/test_frontend_contract.py`, `docs/PROVIDERS.md` |
| R2 | CPCB-style indicative AQI with sub-indices, current-hour window and explicit winter-smog outlook | `app/domain/aqi.py`, `app/domain/_aqi_outlook.py`, `app/data/cpcb_breakpoints.json`, `app/services/plan.py` | `src/features/plan/PlanView.tsx` context metrics, `AqiSummary.tsx` horizon and smog note | `tests/unit/test_aqi.py`, `tests/unit/test_aqi_outlook_wording.py`, `tests/unit/test_local_time_window_resolution.py`, `docs/METHODOLOGY.md` |
| R3 | Household profile, members, routines, timezone and indoor source inputs, plus deterministic profile parsing | `app/schemas/api/profile.py`, `app/api/profile.py`, `app/domain/profile.py`, `app/services/profile.py`, `app/api/households.py`, `app/repositories/*` | `src/features/onboarding/*`, `src/hooks/useSession.ts`, `src/api/endpoints.ts` | `tests/api/test_profile_parse_endpoint.py`, `tests/api/test_api_timezone_and_commute.py::test_household_timezone_default_persist_and_validation`, `tests/api/test_api.py::test_household_requires_and_verifies_token`, frontend `OnboardingForm.test.tsx`, `validateHouseholdDraft.test.ts`, `client.test.ts` |
| R4 | Whole-duration future-only routine shifting with ±30-minute candidates and guard rails | `app/domain/planner/`, `app/domain/exposure.py`, `app/domain/time_windows.py` | `src/features/plan/PlanView.tsx` ranked cards | `tests/unit/test_planner.py`, `tests/unit/test_decisions.py`, `tests/unit/test_local_time_window_resolution.py`, `tests/api/test_api.py::test_different_households_get_different_plans` |
| R5 | Personalized commute/exercise trade-offs and simulator | `app/domain/commute.py`, `app/data/emission_factors.json`, `app/api/plan.py` | `src/features/simulate/SimulatorView.tsx` | `tests/unit/test_exposure_emissions.py`, `tests/unit/test_commute_grounding.py`, `tests/api/test_api_timezone_and_commute.py::test_commute_recommendations_differ_by_current_mode_and_co2e` |
| R6 | Indoor audit, category-ordered fixes and labeled future ventilation heuristic | `app/domain/indoor.py`, `app/data/indoor_rules.json`, `app/api/indoor.py` | `src/features/indoor/IndoorView.tsx`, `IndoorView.a11y.test.tsx`, plan sanity checks | `tests/unit/test_decisions.py`, `tests/unit/test_indoor_category_ranking.py`, `tests/api/test_api.py::test_indoor_audit_and_community_privacy` |
| R7 | Evidence-bearing recommendations, honest wording and impact ledger | `app/domain/recommendations.py`, `app/domain/impact.py`, `app/services/plan.py` | `src/features/plan/PlanView.tsx` top-six cards, grouped remainder, evidence details and impact ledger | `tests/unit/test_grounded_recommendation_wording.py`, `tests/api/test_api.py::test_plan_and_ask_flow`, `PlanView.test.tsx`, `PlanView.contract.test.tsx` |
| R8 | Grounded GenAI narration, safe caching, refusal, fallback and "Why?" flow | `app/services/llm/*`, `app/data/banned_claims.json`, `app/api/plan.py` | `src/features/assistant/AssistantView.tsx`, `PlanView` "Why this recommendation?" | `tests/unit/test_llm.py`, `tests/unit/test_llm_grounding.py`, `tests/unit/test_llm_retry_safety.py`, `tests/api/test_api.py::test_plan_and_ask_flow`, `test_llm_route_rate_limit`, `docs/samples/plan_ai_example.json` |
| R9 | Community pledges with K-anonymity and no individual references | `app/domain/community.py`, `app/services/community.py`, `app/api/community.py`, `app/core/security.py` | `src/features/community/CommunityView.tsx` | `tests/unit/test_community.py`, `tests/unit/test_token_proxy_rate_limits.py`, `tests/api/test_api.py::test_indoor_audit_and_community_privacy` |

## Cross-cutting coverage

| Concern | Backend | Frontend | Evidence |
| --- | --- | --- | --- |
| Layer separation | Domain has no I/O imports | Typed API client only | `tests/unit/test_layering.py` |
| Strict validation | Pydantic `extra="forbid"` | TypeScript strict types and pure draft validation | Backend API tests, `npm run typecheck` |
| Auth and token hygiene | One-time `token_urlsafe(32)` hashed bearer token | In-memory session, no token on reads | `tests/api/test_api.py`, `tests/unit/test_token_proxy_rate_limits.py` |
| Rate limits and spoofing | Global/per-route limits, trusted-proxy-only forwarded IP, bounded buckets | Typed error banner | `tests/api/test_api.py::test_llm_route_rate_limit`, `tests/unit/test_token_proxy_rate_limits.py` |
| Bounded memory | LRU repositories, configurable capacity, TTL expiry | Panels stay mounted; no refetch on tab change | `tests/unit/test_memory_repository_bounds.py`, `App.test.tsx` |
| Time honesty | Local timezone, current-hour AQI, future-only planning/ventilation | Local labels and timezone warning | `tests/unit/test_local_time_window_resolution.py`, `tests/api/test_api_timezone_and_commute.py`, `PlanView.test.tsx` |
| No invented numbers | Python computes all values | UI formats backend values only | `docs/METHODOLOGY.md`, `PlanView.contract.test.tsx` |
| Demo/fallback honesty | Status fields, sample label, fallback reason | Demo/no-AI pills and banners | `tests/api/test_api.py::test_health_and_status`, `src/App.test.tsx` |
| Accessibility | Uniform error envelopes | Skip link, focus styles, reduced motion, tab semantics, labels, axe checks | `App.test.tsx`, `OnboardingForm.test.tsx`, `PlanView.a11y.test.tsx`, `IndoorView.a11y.test.tsx` |
| Contract fixture | Generated from backend response shape | Renders generated fixture without `n/a` | `scripts/dump_air_fixture.py`, `tests/api/test_frontend_contract.py`, `PlanView.contract.test.tsx` |

## Not verified

- Groq behavior for every possible prompt was not exhausted; models, chat, grounded narration and the "Why?" answer passed live with `qwen/qwen3.8-27b` on 2026-11-28, with secrets kept in ignored `backend/.env`.
- MongoDB Atlas TTL expiration over time was not waited out; live connection, indexes and repository smoke on the configured cluster passed.
- OpenAQ: optional and disabled; no key was available.
- Manual browser session: no browser runner was available; frontend tests use mocked `fetch` and jsdom.
- Deployed frontend URL is derived from the Render service name and configured CORS; the deployed backend URL is documented. No browser-driven deployed smoke was run in this session.

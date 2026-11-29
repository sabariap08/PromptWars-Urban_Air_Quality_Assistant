# Incident report: “service unreachable” on Save Household and Build Plan

## Scope

Investigate the reported `Save Household and Build Plan` failure that displays “Something needs attention. The service is unreachable. Please try again.” The investigation covered frontend base URL/proxy, CORS and preflight, timeouts, startup/configuration, plan handler errors, contract drift, rate limiting, and the deployed services.

Runtime evidence was collected on 2026-11-28 with curl and browser-origin headers. Browser DevTools console evidence was unavailable: `NOT VERIFIED`. No application code was changed during diagnosis.

## Environment

- Local repo: `D:\Non Academics\Virtual PromptWars\Challenge 6`
- Local backend: `python -m uvicorn app.main:app --reload`, `http://127.0.0.1:8000`
- Local frontend: `npm run dev`, `http://localhost:5173`
- Deployed frontend: `https://promptwars-urban-air-quality-assistant-1.onrender.com`
- Deployed backend: `https://promptwars-urban-air-quality-assistant.onrender.com`
- Browser origin used in curl: `http://localhost:5173` locally and the deployed frontend URL remotely
- Sanitized request body: `C:\Users\sabar\opencode-workspace\incident-save-household\household.json`
- Raw evidence files: `C:\Users\sabar\opencode-workspace\incident-save-household\`
- Secrets, bearer tokens, and Mongo/Groq credentials were never printed or copied into the repo.

## Evidence

| Check | Result | Status |
| --- | --- | --- |
| Local health direct | `200`, `0.019710s`, ACAO `http://localhost:5173`, request ID `44f51f1b1186` | `RULED OUT` |
| Local status direct | `200`, `0.010627s`, ACAO `http://localhost:5173`, request ID `f347b3e3fe77` | `RULED OUT` |
| Local preflight with `authorization,content-type` | `200`, `0.008017s`, `GET, POST, PUT, OPTIONS`, max-age `600` | `RULED OUT` |
| Local health via Vite proxy | `200`, `0.035752s` | `RULED OUT` |
| Local save household via Vite proxy | `201`, `0.132102s` | `RULED OUT` |
| Local load household via Vite proxy | `200`, `0.134471s` | `RULED OUT` |
| Local forecast via Vite proxy | `200`, `2.357411s` | `RULED OUT` |
| Local plan via Vite proxy | `200`, `2.504897s` | `RULED OUT` |
| Deployed frontend document | `200`, `2.027502s`; built asset `index-C3oad9k5.js` | `RULED OUT` |
| Deployed built API base | `https://promptwars-urban-air-quality-assistant.onrender.com/api/v1` is embedded in the asset | `RULED OUT` |
| Deployed backend status | `200`, `0.699683s`; `app_env=demo`, Mongo, Groq, Open-Meteo configured | `RULED OUT` |
| Deployed preflight with `authorization,content-type` | `200`, `0.767606s`, correct ACAO, methods, and headers | `RULED OUT` |
| Deployed health cold start | `200`, `33.282181s` | `CONFIRMED` timeout hazard |
| Deployed save household | `201`, `0.694783s` | `RULED OUT` |
| Deployed plan | `500`, `1.758021s`; `INTERNAL_ERROR`, `request_id=none` | `CONFIRMED` |
| Deployed plan repeat | `500`, `1.548551s`; same envelope | `CONFIRMED` |
| Deployed plan without Origin | `500`, `1.477948s`; same envelope | `CONFIRMED` |
| Deployed forecast | `500`, `0.943076s`; same envelope | `CONFIRMED` |
| Deployed forecast for two new coordinates | `500`, `0.896121s` then `500`, `0.691863s` | `CONFIRMED` |
| Deployed bad-token plan | `401`, correct `UNAUTHORIZED` envelope, CORS/security/request-ID headers | `RULED OUT` as cause |
| Deployed OpenAPI vs local generated contract | same 13 paths and same component names; only local `ValidationError.ctx`/`input` metadata differs | `RULED OUT` as contract drift |
| Deployed frontend asset vs local build | deployed `index-C3oad9k5.js`; local `index-DYPmfCLB.js` | stale/deployment config difference; exact commit `NOT VERIFIED` |
| Shared Mongo snapshot | one `air:28.6:77.2:Asia/Kolkata:live` document; `expires_at` stored as native datetime | `CONFIRMED` |
| Exact deployed exception/stack | Render logs were unavailable locally (no API key or CLI) | `NOT VERIFIED` |

## Hypothesis results

- **H1 base URL/proxy:** `RULED OUT`. The browser-facing asset embeds the correct deployed backend base URL, local proxy reaches `/api/v1`, and local proxied health/save/load/forecast/plan all succeed.
- **H2 CORS/preflight:** `RULED OUT` for normal responses. Preflight is correct locally and remotely. However, unhandled 500 responses lack `access-control-allow-origin`, `vary: Origin`, security headers, and `x-request-id`, so a server error becomes an opaque fetch failure in the browser.
- **H3 timeout:** `CONFIRMED` hazard. Frontend aborts at `15_000` ms; backend `request_timeout_seconds` defaults to `15.0`; deployed cold start took `33.28s`. There is no explicit plan time budget below the frontend deadline.
- **H4 startup/config:** `RULED OUT` for observed local/deployed startup. Both report configured providers and database. The deployed backend is running an older or differently built asset than local, but the exact commit is `NOT VERIFIED`.
- **H5 plan-handler exception:** `CONFIRMED`. Deployed plan and forecast return an unhandled `INTERNAL_ERROR` envelope with `request_id=none`; current local code succeeds for the same payload.
- **H6 contract drift:** `RULED OUT`. Same paths and component names; frontend generated types and contract tests passed the final gate.
- **H7 rate limiting:** `RULED OUT`. Rate-limit failures use `ApiError` and return structured JSON through middleware; bad-token and expected-error requests retain CORS headers.
- **H8 deployed repeat:** `CONFIRMED`; deployed failure is reproducible and is not a local-only condition.

## Root cause

The user-visible message is caused by a deployed server-side 500 being converted into a browser network error:

1. Deployed `GET /api/v1/air/forecast` and `POST /api/v1/households/{id}/plan` raise an unhandled exception.
2. FastAPI’s generic exception handler runs outside the CORS and security middleware stack, so the 500 response has no `access-control-allow-origin`, `vary: Origin`, `x-request-id`, or security headers.
3. The browser blocks cross-origin reading of that response; `fetch` rejects.
4. `frontend/src/api/request.ts` maps every failed `fetch` to `ApiError(0, 'NETWORK_ERROR', 'The service is unreachable. Please try again.')`, producing the reported message even though the server returned JSON.
5. The independent cold-start timeout can produce the same message before any request completes.

The exact underlying deployed exception is `NOT VERIFIED` because Render logs were not available. A concrete defective path exists in the deployed-era snapshot handling: Mongo stores `expires_at` as a native datetime, and `datetime.fromisoformat()` raises `TypeError` on a datetime object. Current local code normalizes it in `MongoSnapshots.get`; the deployed 500 behavior is consistent with code that does not.

## Required fixes

1. Add a catch-all JSON error middleware inside the CORS stack so unexpected 500 responses keep CORS, security, and request-ID headers and remain readable by the browser.
2. Make snapshot freshness parsing accept both ISO strings and native datetimes, and treat malformed values as stale rather than fatal.
3. Add an explicit plan time budget below the frontend timeout so planning fails with a structured JSON response instead of an abort.
4. Extend non-production default CORS origins to Vite preview ports `4173`; keep production origins explicit and never use `*`.
5. Increase the frontend request deadline above the backend plan budget while preserving structured timeout errors.
6. Add failing-first backend and frontend regression tests for each fix, then rerun the full gate.

## Remediation implemented

- `ErrorBoundaryMiddleware` is registered before CORS so unexpected exceptions become structured `INTERNAL_ERROR` responses with `access-control-allow-origin`, `vary: Origin`, security headers and `x-request-id`.
- `AirQualityService._fresh` accepts ISO strings and native timezone-aware or naive datetimes, normalizes them to UTC, and treats malformed expiry values as stale.
- `Settings.plan_time_budget_seconds` defaults to `30` seconds; `POST /api/v1/households/{id}/plan` returns `504 PLAN_TIME_BUDGET_EXCEEDED` when that budget expires.
- Demo CORS defaults include Vite preview ports `4173`; production requires explicit `ALLOWED_ORIGINS` and rejects `*`.
- Frontend requests prefer `VITE_API_BASE_URL`, retain the legacy `VITE_API_URL` fallback, and abort after `45` seconds.
- Mongo server-selection and connect timeouts are configurable through `MONGODB_SERVER_SELECTION_TIMEOUT_MS` and `MONGODB_CONNECT_TIMEOUT_MS`.

## Failing-first evidence

Before implementation, the selected backend suite failed with `assert 500 == 504`, `TypeError: fromisoformat: argument must be str`, `DID NOT RAISE ValidationError` for production origins, a missing preview-origin assertion, missing Mongo timeout settings, and missing Mongo constructor arguments. The frontend suite failed with the wrong base URL and requests settling before the intended 45-second deadline. After implementation, `10` selected backend tests and `6` client tests passed.

## Verification status

- Local reproduction: `PASS`
- Deployed reproduction: `PASS`
- Focused regression tests after fixes: `PASS`
- Browser console evidence: `NOT VERIFIED`
- Render application logs: `NOT VERIFIED`
- Post-fix clean-clone browser verification: pending

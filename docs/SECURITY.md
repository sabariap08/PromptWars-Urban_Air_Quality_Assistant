# Security and privacy

## Secrets

- Server secrets are read only by `backend/app/core/config.py`.
- `.env.example` lists every supported variable. `.env` is ignored by Git.
- No credential values are committed or logged.
- Production mode fails fast unless `GROQ_API_KEY`, `GROQ_MODEL`, `MONGODB_URI` and `COMMUNITY_HMAC_SECRET` are present.
- Demo mode generates an ephemeral community HMAC secret on startup. Pledge references from one process run cannot be linked to another.
- The Groq model is never hardcoded; `GROQ_MODEL` must be chosen after checking `/v1/models` with the operator's key.

## Household access

- A bearer token is generated with `secrets.token_urlsafe(32)`.
- The raw token appears once in the creation response. Only its SHA-256 hash is stored.
- Reads, plan generation, simulation, pledges and assistant calls require the bearer token.
- Responses never include `token_hash`, and read responses omit the raw token.
- The frontend keeps the token in module memory, not `sessionStorage` or `localStorage`. Closing or reloading the tab discards it.

## Input validation

- All Pydantic request schemas use `extra="forbid"`.
- Coordinates, times, durations, member counts, community codes and question lengths are bounded.
- Community codes match `^[A-Za-z0-9_-]{4,24}$`.
- User note and assistant question text are sanitized before entering prompts.
- Provider payloads are validated for equal-length arrays, numeric types and negative values.

## Community privacy

- A pledge stores action ID, ISO week, community code and an HMAC-SHA256 household reference.
- The HMAC key is server-side only.
- Aggregates are hidden until at least `K_ANONYMITY_THRESHOLD` distinct references exist.
- No household ID, raw token or free-text pledge enters the aggregate response.

## HTTP hardening

- CORS origins come from `ALLOWED_ORIGINS`. Demo mode includes localhost dev and preview ports `5173` and `4173`; production requires explicit origins and rejects wildcard origins. Credentials are not allowed for wildcard origins.
- Security headers include `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, a restrictive `Permissions-Policy` and a `Content-Security-Policy` with `object-src 'none'`, `base-uri 'self'` and `frame-ancestors 'none'`.
- A coarse sliding-window limit applies per client IP before routing. `X-Forwarded-For` is honored only when the immediate peer is listed in `TRUSTED_PROXIES`; otherwise it is ignored.
- Rate-limit buckets and in-memory repositories are bounded; stale buckets are removed and repository entries use LRU eviction.
- Stricter per-minute and per-day limits apply to plan and assistant routes. Free-form user notes and follow-up questions are capped at 300 characters, sanitized and treated as quoted data, not instructions.
- Errors use a uniform envelope and never include stack traces, secrets or raw provider credentials. Unexpected exceptions are converted inside the CORS stack so browser clients can read the safe envelope. Groq failures are reduced to safe reason codes such as `LLM_TIMEOUT`, `LLM_CONNECTION_ERROR` or `LLM_429`.
- Request IDs are attached to responses and logs; tokens are not logged.

## Automated checks

- `scripts/gate.py` runs `bandit` for backend source and `scripts/scan_secrets.py` over tracked text files.
- `eslint-plugin-security` is enforced by `npm run lint`; `npm audit --audit-level=high` and `python -m pip_audit -r requirements.lock.txt` are part of the full gate.
- Dependabot checks pip, npm and GitHub Actions dependencies weekly.

## Data handling

- Repositories use MongoDB when `MONGODB_URI` is configured; otherwise they use in-memory repositories and data disappears on restart. The local `backend/.env` is ignored and untracked.
- MongoDB collections use TTL indexes for snapshots, plans, pledges and narration cache. Household rows expire after 180 days of inactivity.
- LLM prompts contain only the validated plan bundle and provider metadata, never tokens or household identifiers.

## Residual risks

- Groq was live-verified with ignored local credentials in `backend/.env` on 2026-11-28; no key, token or raw model response is committed or logged. MongoDB Atlas connectivity and indexes were verified with the same ignored file; credentials are not committed or logged.
- Rate-limit counters are process-local in this prototype; a multi-instance deployment needs shared storage.
- Trusted proxy IPs must be configured correctly; an untrusted client cannot spoof `X-Forwarded-For`, but a misconfigured deployment can.
- Holding the token only in memory avoids browser persistence but not compromise of an active tab, and a full reload requires creating or loading a household again.
- The application does not implement full account recovery; losing the one-time token means creating a new household.

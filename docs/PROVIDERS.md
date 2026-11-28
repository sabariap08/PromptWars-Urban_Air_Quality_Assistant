# Provider verification (Phase 0)

Verified on **2026-11-27** from this workspace. Live requests were made with `webfetch`; results below are facts observed, not assumptions. Tests never call live services.

## Open-Meteo Air Quality API — PASS (live request)

Request:

`https://air-quality-api.open-meteo.com/v1/air-quality?latitude=28.6139&longitude=77.2090&hourly=pm2_5,pm10,nitrogen_dioxide,sulphur_dioxide,ozone,carbon_monoxide&timezone=UTC&forecast_days=2&past_days=1`

Observed:

- HTTP 200, JSON with `hourly.time` plus all six requested arrays; `hourly_units` = `μg/m³` for all six.
- `past_days=1` and `forecast_days=2` worked; returned 72 hourly steps.
- Timestamps in requested timezone (GMT here); `timezone=GMT`, `utc_offset_seconds=0`, `latitude=28.599998`, `longitude=77.20001` (grid cell differs from request).
- No key was supplied. Docs confirm `apikey` is only required for commercial use with a `customer-` server.
- Docs: global CAMS domain is 0.4° (~45 km), 3-hourly native resolution, 5-day forecast; Europe domain is 0.1° (~11 km), hourly, 4 days. `forecast_days` accepts 0–7, `past_days` 0–92. All returned pollutant values are model output, not station observations.
- Attribution requirement: CAMS ENSEMBLE data provider + Open-Meteo. Terms: non-commercial only, <10,000 calls/day, <5,000/hour, <600/minute, CC-BY 4.0.
- Decision: primary provider. Cache by rounded coordinates and variable set; 2-hour snapshot TTL; label all derived values as modeled.

Source: <https://open-meteo.com/en/docs/air-quality-api>, <https://open-meteo.com/en/terms>.

## Open-Meteo Forecast API — PASS (live request)

Request:

`https://api.open-meteo.com/v1/forecast?latitude=28.6139&longitude=77.2090&hourly=temperature_2m,relative_humidity_2m,wind_speed_10m,boundary_layer_height&timezone=UTC&forecast_days=2`

Observed: HTTP 200; `hourly.time` plus `temperature_2m` (°C), `relative_humidity_2m` (%), `wind_speed_10m` (km/h), `boundary_layer_height` (m). All arrays equal length (48). No key needed. Used for winter-smog context only; it does not drive safety decisions.

## Open-Meteo Geocoding API — PASS (live request)

Request: `https://geocoding-api.open-meteo.com/v1/search?name=Delhi&count=3&language=en&format=json`

Observed: HTTP 200; `results[]` with `id`, `name`, `latitude`, `longitude`, `country`, `admin1`, `timezone`, `population`. Country disambiguation is possible. Extra unsupported query parameters were ignored. Decision: primary geocoder, cached by normalized query. The strict API schema keeps only `id`, `name`, `latitude`, `longitude`, `country`, `admin1` and `timezone`; extra provider fields are dropped.

## Groq — PASS (live account verification, 2026-11-28)

- A user-provided key and model are configured only in ignored local `backend/.env`; no secret is committed, printed, or copied into docs.
- `GET https://api.groq.com/openai/v1/models` with the configured key returned **200**, and `qwen/qwen3.8-27b` was present in the model list.
- Direct chat completion and the application's `POST /api/v1/households/{id}/plan` flow both succeeded; live plan reported `narration_mode: "ai"` with no fallback reason.
- The application's `POST /api/v1/households/{id}/ask` flow also succeeded after prompt hardening (`PROMPT_VERSION = "2026-11-28-v1"`, answer limit of 400 characters and at most five evidence IDs).
- A sanitized real response is preserved in `docs/samples/plan_ai_example.json`; household IDs and timestamps were normalized and no token or key appears in the sample.
- Decision: `GROQ_MODEL` remains operator-controlled and no model is hardcoded. If key or model is absent, narration and follow-ups use the deterministic fallback and the UI says so. Per-account quotas were not exhausted, so rate-limit behavior beyond the enforced application window was not tested.

## MongoDB Atlas — PASS (configured existing database)

- A user-provided Atlas URI was configured in the ignored local `backend/.env`; no credential is committed or printed.
- `MONGODB_DB=urban_air` selects the shared database. Connection, idempotent index creation and collection listing in `urban_air` passed.
- `tests/integration/test_mongo.py` now runs from that configuration and passed using a short-lived `ua_smoke_*` database on the same cluster; it exercises households, snapshots, plans, pledges, narration cache, datetime TTL fields and indexes.
- `COMMUNITY_HMAC_SECRET` remains unset, so demo mode still uses an ephemeral HMAC secret. Production mode requires all secrets.

## OpenAQ — DISABLED BY DEFAULT

- No `OPENAQ_API_KEY` is present. An optional client interface exists but is disabled; modeled values are never relabeled as measured.

## CPCB AQI methodology — PASS (official documents reviewed)

Sources reviewed 2026-11-27:

- <https://cpcb.gov.in/upload/national-air-quality-index/About_AQI.pdf>
- <https://cpcb.nic.in/upload/NAAQS_2019.pdf>
- <https://app.cpcbccr.com/ccr_docs/How_AQI_Calculated.pdf>

Confirmed:

- Six categories: Good 0–50, Satisfactory 51–100, Moderately Polluted 101–200, Poor 201–300, Very Poor 301–400, Severe 401–500.
- Sub-index: `Ip = ((Ihi - Ilo)/(BPhi - BPlo)) * (Cp - BPlo) + Ilo`; overall AQI = worst sub-index; dominant pollutant = that pollutant.
- Minimum three pollutants, one of which must be PM2.5 or PM10; at least 16 hours of data per sub-index (implemented as a configurable completeness requirement).
- Averaging: 24-hour for PM10, PM2.5, NO2, SO2; 8-hour for CO and O3. CO breakpoints are in mg/m³, so μg/m³ is divided by 1000.
- Breakpoints (μg/m³ except CO in mg/m³): PM2.5 0–30 / 31–60 / 61–90 / 91–120 / 121–250 / 250+; PM10 0–50 / 51–100 / 101–250 / 251–350 / 351–430 / 430+; NO2 0–40 / 41–80 / 81–180 / 181–280 / 281–400 / 400+; SO2 0–40 / 41–80 / 81–380 / 381–800 / 801–1600 / 1600+; O3 8h 0–50 / 51–100 / 101–168 / 169–208 / 209–748 (1-hour when 8-hour >208) / 748+; CO 0–1 / 1.1–2 / 2.1–10 / 10.1–17 / 17.1–34 / 34+.
- Decision: seed `backend/app/data/cpcb_breakpoints.json` with these values, review date and URLs. Because input is a forecast, output is labeled "CPCB-style AQI, indicative (modeled)" and is not an official CPCB measurement.

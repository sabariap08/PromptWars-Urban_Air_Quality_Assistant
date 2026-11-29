# Methodology

All methods below are implemented in `backend/app/domain/` and documented in JSON tables under `backend/app/data/`. They are planning heuristics, not clinical or regulatory measurements.

## Input validation

`validation.py` merges Open-Meteo air and weather hourly arrays by UTC timestamp. `time_windows.py` resolves the household IANA timezone, defaults invalid/missing zones to `Asia/Kolkata`, splits hours into the trailing and future local windows, and formats every user-facing clock with its zone abbreviation.

- Missing, non-numeric and negative values become missing, not zero.
- Implausibly high values are kept but flagged in `suspect`.
- Unequal array lengths are recorded as errors.
- Completeness is the fraction of expected air-pollutant cells that are present.
- Weather values provide context only. They never change an exposure ranking.

## CPCB-style AQI

`aqi.py` follows the structure in the official CPCB documents recorded in `docs/PROVIDERS.md`:

- 24-hour means for PM2.5, PM10, NO2 and SO2; 8-hour means for O3 and CO.
- At least 16 values for 24-hour means and 6 values for 8-hour means.
- Ozone above 208 µg/m³ uses the 1-hour value, as described in CPCB guidance.
- CO is divided by 1000 because breakpoints are in mg/m³.
- Sub-index interpolation uses floored concentrations:
  `Ip = ((Ihi - Ilo) / (BPhi - BPlo)) * (Cp - BPlo) + Ilo`.
- Overall AQI is the worst valid sub-index; that pollutant is the dominant pollutant.
- At least three pollutants are required, including PM2.5 or PM10.
- Values above a final breakpoint return that band's lower AQI boundary rather than inventing an extrapolated number; the reason list explicitly says the AQI is saturated, and the breakpoint data carries the same note.
- The headline value uses the 24 hours ending at the current local hour. A separate next-24-hour outlook uses only future hours.

The result is always labeled `CPCB-style AQI, indicative (modeled)`. Input is a model forecast, so the output is not an official CPCB observation.

## Exposure index

`exposure.py` computes a relative index with a baseline of 100, defined as 25 µg/m³ PM2.5 for 8 hours:

```text
raw = mean_pm2_5 * duration_hours * breathing_factor * microenvironment_factor * sensitivity_multiplier
index = raw / (25 * 8 / 100)
```

Breathing and microenvironment factors are low/high ranges from `exposure_assumptions.json`. Sensitivity multipliers are adult `1.0`, child `1.25`, elderly `1.3`, and explicitly sensitive `1.5`. Results are rounded to at most two significant figures. The index expresses relative differences, not absorbed dose.

## Routine shifting

The planner modules under `app/domain/planner/` evaluate every future 30-minute local start inside each routine's declared window.

- Each candidate is scored by the mean PM2.5 over the whole activity duration using prefix sums and fractional-hour overlaps, never by a single hourly value.
- A routine whose usual time has already passed rolls to the next local day; nonexistent DST local times are skipped safely.
- Forecast uncertainty is `(lead_hour_penalty * hours_beyond_24) + (low_completeness_penalty * missing_fraction)`, multiplied by the sensitivity multiplier. Lead hours are measured from the current local hour, not from the first row in the payload.
- A shift is recommended only when improvement is at least `MIN_IMPROVEMENT` and greater than the uncertainty band.
- If the best window reaches very poor/severe, or poor for a sensitive member, the action becomes indoor/shorter instead of a shift.
- Otherwise the routine is kept. The UI shows the uncertainty and reason for every decision.

## Commute comparison

`commute.py` uses `emission_factors.json` for indicative passenger-kilometre CO2e and speed. The household's actual routine mode is always kept as the baseline, indoor is excluded from travel alternatives, CO2e uses each mode's documented occupancy, and trip PM is the weighted mean over the future local trip window. Exposure uses the same exposure model with mode-specific microenvironment factors. Modes are ranked by:

```text
0.6 * normalized_high_exposure + 0.4 * normalized_high_co2e
```

This is a trade-off score, explicitly not a safety rating. Avoided CO2e is claimed only when the best alternative is lower than the actual current mode; otherwise the saving is zero with an explanatory note. All outputs remain ranges.

## Indoor audit

`indoor.py` reads `indoor_rules.json`. Triggered rules are ranked by:

```text
10 * benefit_weight + 3 * cost_weight + 2 * effort_weight + evidence_weight
```

Caveats and sources travel with every fix. Ranking honors the category order in `indoor_rules.json` before benefit/cost/effort weights, so a severe source is not buried by a lower-severity but cheap fix. The ventilation heuristic picks the single cleanest modeled one-hour window in the next 24 hours from the current local hour and is allowed only for good/satisfactory/moderate categories. It is labeled as a heuristic based on modeled outdoor data; no indoor AQI is claimed.

## Impact ledger

`impact.py` compares a baseline day with the planned day.

- Relative change is a range derived from baseline low/high and plan low/high.
- Weekly saving multiplies the daily range by 7 and states the "typical day" assumption.
- `uncertain_benefit` is true when the range crosses zero.
- Limitations always state that this is not measurement and no health effect is claimed.

## GenAI contract

`app/services/llm/` keeps generated text bounded:

- Prompts include the prompt version, data provenance, validated item facts, assumptions and banned phrases.
- The model must return strict JSON matching `NarrationOutput` or `AskOutput`.
- Every narration item must reference a real `item_id` and `rule_id`; every answer must reference real evidence IDs.
- Numbers in generated text are normalized against the backend facts.
- Banned medical/guarantee phrases force fallback; medical questions are refused.
- If key, model, JSON contract or grounding check fails, deterministic fallback narration is used and the reason code is returned.
- Only successful AI output and deterministic `NO_AI` results are cached; transient failures are never cached.
- SDK timeout/connection failures and retryable HTTP statuses get one retry with delay capped at three seconds; error reason codes never expose raw exception text or credentials.

## Community aggregation

Pledges store a pseudonymous HMAC-SHA256 household reference with a server secret. A weekly aggregate is visible only when the number of distinct references is at least `K_ANONYMITY_THRESHOLD`. Below the threshold the response says the aggregate is hidden. No individual pledge text or household identifier is returned.

## Known limitations

- Open-Meteo is a model. In Delhi, global CAMS resolution is approximately 0.4° and three-hourly native, which is coarse for street-level decisions.
- Forecast values can be wrong and are not a substitute for an official bulletin.
- Indoor source rules do not measure indoor concentration.
- Emission and breathing factors are illustrative for this prototype and were not field-validated for this deployment.
- Groq models, chat and the grounded plan/ask flow were live-verified with `qwen/qwen3.8-27b` on 2026-11-28; every response was still constrained to validated plan facts and evidence IDs.
- MongoDB Atlas connection, indexes and repository smoke were verified against the configured existing database; long-term TTL expiry over time was not waited out.
- No manual browser session was run; frontend evidence comes from mocked Vitest/axe tests and a production build.

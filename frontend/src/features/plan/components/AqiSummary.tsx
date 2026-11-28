import type { Forecast, Household, Plan } from '../../../types/api'
import { formatLocalTime, formatTime, formatTimeZoneLabel } from '../../../utils/format'

type Props = { plan: Plan; forecast: Forecast | null; household: Household }

function firstText(...values: unknown[]): string | null {
  for (const value of values) {
    if (typeof value === 'string') return value
  }
  return null
}

function ContextFacts({
  plan,
  forecast,
  zoneLabel,
  localTimeText,
}: {
  plan: Plan
  forecast: Forecast | null
  zoneLabel: string
  localTimeText: string
}) {
  const outlook = firstText(plan.data_notes.outlook)
  const smogContext = firstText(plan.data_notes.smog_context)
  const windowLabel = firstText(plan.aqi.window_label, plan.aqi.window_end)
  return (
    <>
      <dl className="facts facts--context">
        <div>
          <dt>Current local time</dt>
          <dd>{localTimeText}</dd>
        </div>
        <div>
          <dt>Time zone</dt>
          <dd>{zoneLabel}</dd>
        </div>
        <div>
          <dt>AQI window</dt>
          <dd>{windowLabel ?? 'n/a'}</dd>
        </div>
        <div>
          <dt>Outlook</dt>
          <dd>{outlook ?? 'Not available'}</dd>
        </div>
      </dl>
      {smogContext ? <p className="muted">{smogContext}</p> : null}
      {forecast?.timezone_defaulted ? (
        <p className="muted">
          Time zone was defaulted; local times are approximate for this location.
        </p>
      ) : null}
      {forecast?.warnings.map((warning, index) => (
        <p className="muted" key={`warning-${index}`}>
          {warning}
        </p>
      ))}
    </>
  )
}

function ContextMetrics({ plan }: { plan: Plan }) {
  return (
    <div className="metrics">
      <div>
        <span>CPCB-style AQI</span>
        <strong>{plan.aqi.value ?? 'n/a'}</strong>
        <small>{plan.aqi.category}</small>
      </div>
      <div>
        <span>Forecast window</span>
        <strong>{plan.aqi.window_end ? formatTime(plan.aqi.window_end) : 'n/a'}</strong>
        <small>{String(plan.data_notes.provenance ?? '')}</small>
      </div>
      <div>
        <span>Completeness</span>
        <strong>{Math.round(plan.aqi.completeness * 100)}%</strong>
        <small>{plan.recommendations.length} recommendations</small>
      </div>
    </div>
  )
}

/**
 * Summarizes the plan's AQI context, timezone, outlook and forecast warnings.
 * @param plan - Generated plan supplying AQI, narration and data notes.
 * @param forecast - Optional forecast supplying local time and warnings.
 * @param household - Household used for its timezone fallback.
 * @returns A context card; unknown or invalid timestamps are shown as the raw string.
 */
export function AqiSummary({ plan, forecast, household }: Props) {
  const timezone = forecast?.timezone ?? household.location.timezone
  const zoneLabel = formatTimeZoneLabel(timezone, forecast?.timezone_defaulted)
  const localTimeText = forecast?.now_label
    ? formatLocalTime(forecast.now_label, timezone)
    : formatLocalTime(plan.generated_at, timezone)
  return (
    <section className="card">
      <h2>Today's context for {household.location.display_name}</h2>
      <ContextFacts
        plan={plan}
        forecast={forecast}
        zoneLabel={zoneLabel}
        localTimeText={localTimeText}
      />
      <ContextMetrics plan={plan} />
      <p className="muted">{plan.narration.summary}</p>
    </section>
  )
}

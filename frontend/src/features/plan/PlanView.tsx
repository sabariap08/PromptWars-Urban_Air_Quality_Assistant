import { Banner } from '../../components/Banner'
import { Card } from '../../components/Card'
import type {
  Forecast,
  ForecastHour,
  Household,
  Plan,
  Recommendation,
  RecommendationKind,
} from '../../types/api'
import { formatLocalTime, formatRange, formatTime, formatTimeZoneLabel, titleCase } from '../../utils/format'

type Props = {
  plan: Plan
  forecast: Forecast | null
  household: Household
  onWhy: (item: Recommendation) => void
  currentHourIndex?: number
}

const HOURS_TO_SHOW = 8
const TOP_RECOMMENDATIONS = 6
const KIND_GROUPS: Array<{ key: string; label: string; kinds: RecommendationKind[] }> = [
  { key: 'indoor', label: 'Indoor', kinds: ['indoor', 'window'] },
  { key: 'commute', label: 'Commute', kinds: ['shift', 'commute'] },
  { key: 'community', label: 'Community', kinds: ['community'] },
  { key: 'other', label: 'Other', kinds: ['general', 'keep'] },
]

function lastIndexAtOrBefore(hours: ForecastHour[], timeMs: number): number {
  let found = -1
  hours.forEach((hour, index) => {
    const timestamp = Date.parse(hour.timestamp)
    if (!Number.isNaN(timestamp) && timestamp <= timeMs) found = index
  })
  return found
}

function indexFromNowLabel(hours: ForecastHour[], nowLabel?: string | null): number {
  if (!nowLabel) return -1
  const exact = hours.findIndex((hour) => hour.timestamp === nowLabel)
  if (exact >= 0) return exact
  const iso = nowLabel.match(/\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2})?(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?/)?.[0]
  for (const candidate of [nowLabel, iso]) {
    if (!candidate) continue
    const parsed = Date.parse(candidate)
    if (Number.isNaN(parsed)) continue
    const index = lastIndexAtOrBefore(hours, parsed)
    if (index >= 0) return index
  }
  return -1
}

function currentHourStart(
  hours: ForecastHour[],
  options: { nowLabel?: string | null; currentIndex?: number; nowMs?: number } = {},
): number {
  const provided = options.currentIndex
  if (typeof provided === 'number' && Number.isInteger(provided)) {
    return Math.max(0, Math.min(provided, hours.length - 1))
  }
  const labelled = indexFromNowLabel(hours, options.nowLabel)
  if (labelled >= 0) return labelled
  const derived = lastIndexAtOrBefore(hours, options.nowMs ?? Date.now())
  if (derived >= 0) return derived
  return Math.max(0, hours.length - HOURS_TO_SHOW)
}

function displayNumber(value: unknown, suffix = ''): string {
  return typeof value === 'number' && Number.isFinite(value)
    ? `${Number(value.toFixed(1)).toString()}${suffix}`
    : 'n/a'
}

function numeric(value: unknown): number {
  return typeof value === 'number' && Number.isFinite(value) ? value : 0
}

function kindLabel(kind: RecommendationKind): string {
  return kind === 'keep' ? 'Keep' : titleCase(kind)
}

function confidenceMarker(confidence: Recommendation['confidence']): string {
  if (confidence === 'high') return '✓'
  if (confidence === 'medium') return '~'
  return '!'
}


function RecommendationCard({ item, onWhy }: { item: Recommendation; onWhy: () => void }) {
  const change = item.impact.relative_change
    ? `${formatRange(item.impact.relative_change, '')} relative change`
    : item.impact.note ?? 'No quantified saving claimed.'
  return (
    <article className="recommendation">
      <div className="row row--between">
        <h3>
          {item.rank}. {kindLabel(item.kind)}
        </h3>
        <span className={`pill pill--${item.confidence}`}>
          <span aria-hidden="true">{confidenceMarker(item.confidence)} </span>
          Confidence: {item.confidence}
        </span>
      </div>
      <p>{item.action}</p>
      <dl className="facts">
        <div>
          <dt>Exposure index</dt>
          <dd>{formatRange(item.impact.exposure_index)}</dd>
        </div>
        <div>
          <dt>Change</dt>
          <dd>{change}</dd>
        </div>
        {item.impact.co2e_g ? (
          <div>
            <dt>CO2e</dt>
            <dd>{formatRange(item.impact.co2e_g, ' g')}</dd>
          </div>
        ) : null}
      </dl>
      <details>
        <summary>Evidence and assumptions</summary>
        <p>
          <strong>Rule:</strong> {item.evidence.rule_id} � <strong>Provenance:</strong>{' '}
          {item.evidence.provenance}
        </p>
        <p className="muted">Sources: {item.evidence.sources.join('; ')}</p>
        <p className="muted">Fetched: {formatTime(item.evidence.fetched_at)}</p>
        <ul>
          {[...item.evidence.assumptions, ...item.assumptions].map((assumption, index) => (
            <li key={index}>{assumption}</li>
          ))}
        </ul>
      </details>
      <button type="button" className="link-button" onClick={onWhy}>
        Why this recommendation?
      </button>
    </article>
  )
}

export function PlanView({ plan, forecast, household, onWhy, currentHourIndex }: Props) {
  const demo = plan.status.demo_data === true || forecast?.demo === true
  const lowConfidence = plan.status.low_confidence === true || forecast?.low_confidence === true
  const timezone = forecast?.timezone ?? household.location.timezone
  const start = forecast
    ? currentHourStart(forecast.hours, {
        nowLabel: forecast.now_label,
        currentIndex: currentHourIndex,
      })
    : 0
  const visibleHours = forecast ? forecast.hours.slice(start, start + HOURS_TO_SHOW) : []
  const zoneLabel = formatTimeZoneLabel(timezone, forecast?.timezone_defaulted)
  const tableSubtitle = `Accessible table of the hourly inputs used by this plan. Time zone: ${zoneLabel}.`
  const top = plan.recommendations.slice(0, TOP_RECOMMENDATIONS)
  const rest = plan.recommendations.slice(TOP_RECOMMENDATIONS)
  const grouped = KIND_GROUPS.map((group) => ({
    ...group,
    items: rest.filter((item) => group.kinds.includes(item.kind)),
  })).filter((group) => group.items.length > 0)
  const outlook = typeof plan.data_notes.outlook === 'string' ? plan.data_notes.outlook : null
  const windowLabel = plan.aqi.window_label ?? plan.aqi.window_end ?? null
  const localTimeText = forecast?.now_label
    ? formatLocalTime(forecast.now_label, timezone)
    : formatLocalTime(plan.generated_at, timezone)

  return (
    <div className="stack">
      <Banner
        title={demo ? 'Demo data in use' : 'Modeled forecast in use'}
        tone={demo || lowConfidence ? 'warning' : 'info'}
      >
        {String(plan.data_notes.label ?? plan.aqi.label)}. Values are modeled, not measured.{' '}
        {plan.narration.mode === 'ai' ? 'AI wording was checked against backend numbers.' : 'Plain-language summary was generated without AI.'}
      </Banner>

      <section className="card">
        <h2>Today's context for {household.location.display_name}</h2>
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
        {forecast?.timezone_defaulted ? (
          <p className="muted">Time zone was defaulted; local times are approximate for this location.</p>
        ) : null}
        {forecast?.warnings.map((warning, index) => (
          <p className="muted" key={`warning-${index}`}>{warning}</p>
        ))}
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
        <p className="muted">{plan.narration.summary}</p>
      </section>

      {forecast && forecast.hours.length > 0 ? (
        <Card title="Next modeled hours" subtitle={tableSubtitle}>
          <div className="pm-chart" aria-hidden="true">
            {visibleHours.map((hour, index) => (
              <div
                className="pm-bar"
                key={`bar-${hour.timestamp}-${index}`}
                style={{ height: `${Math.max(4, Math.min(100, numeric(hour.pm2_5) * 0.8))}%` }}
              />
            ))}
          </div>
          <p className="muted">Graphical bars are decorative; the table below is the accessible equivalent.</p>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th scope="col">Local time</th>
                  <th scope="col">PM2.5 (�g/m�)</th>
                  <th scope="col">PM10 (�g/m�)</th>
                  <th scope="col">NO2 (�g/m�)</th>
                  <th scope="col">Temperature (�C)</th>
                  <th scope="col">Wind (km/h)</th>
                </tr>
              </thead>
              <tbody>
                {visibleHours.map((hour, index) => (
                  <tr key={`${hour.timestamp}-${index}`}>
                    <th scope="row">{formatLocalTime(hour.timestamp, timezone)}</th>
                    <td>{displayNumber(hour.pm2_5)}</td>
                    <td>{displayNumber(hour.pm10)}</td>
                    <td>{displayNumber(hour.nitrogen_dioxide)}</td>
                    <td>{displayNumber(hour.temperature_2m)}</td>
                    <td>{displayNumber(hour.wind_speed_10m)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="muted">Values are modeled, not measured; this table is the chart alternative.</p>
        </Card>
      ) : null}

      <Card title="Ranked household actions" subtitle="Ordering and numbers are computed in Python; AI only explains.">
        <div className="stack">
          {top.map((item) => (
            <RecommendationCard key={item.item_id} item={item} onWhy={() => onWhy(item)} />
          ))}
          {grouped.length > 0 ? (
            <section aria-label="More recommendations" className="stack">
              <h3 className="muted">More recommendations</h3>
              {grouped.map((group) => (
                <details key={group.key} role="group" aria-label={group.label}>
                  <summary>{group.label} ({group.items.length})</summary>
                  <div className="stack details-stack">
                    {group.items.map((item) => (
                      <RecommendationCard key={item.item_id} item={item} onWhy={() => onWhy(item)} />
                    ))}
                  </div>
                </details>
              ))}
            </section>
          ) : null}
        </div>
      </Card>

      <Card title="Impact ledger" subtitle="Ranges, never guaranteed savings.">
        <dl className="facts">
          <div>
            <dt>Baseline exposure index</dt>
            <dd>{formatRange(plan.impact.baseline_exposure)}</dd>
          </div>
          <div>
            <dt>Plan exposure index</dt>
            <dd>{formatRange(plan.impact.plan_exposure)}</dd>
          </div>
          <div>
            <dt>Relative change</dt>
            <dd>{formatRange(plan.impact.relative_change)}</dd>
          </div>
          <div>
            <dt>CO2e avoided</dt>
            <dd>{formatRange(plan.impact.co2e_avoided_g, ' g')}</dd>
          </div>
          <div>
            <dt>Weekly exposure saving</dt>
            <dd>{formatRange(plan.impact.weekly_exposure_saving)}</dd>
          </div>
        </dl>
        <ul>
          {[...plan.impact.assumptions, ...plan.impact.limitations].map((note, index) => (
            <li key={index}>{note}</li>
          ))}
        </ul>
      </Card>

      <Card title="Sanity checks" subtitle="Shown with every plan so claims stay bounded.">
        <ul>
          <li>No medical diagnosis or guaranteed health outcome is claimed.</li>
          <li>No indoor AQI is claimed; indoor actions are source-reduction ideas.</li>
          <li>Exposure and CO2e are illustrative ranges from stated factors.</li>
          {plan.narration.caveats.map((caveat, index) => (
            <li key={index}>{caveat}</li>
          ))}
        </ul>
      </Card>
    </div>
  )
}

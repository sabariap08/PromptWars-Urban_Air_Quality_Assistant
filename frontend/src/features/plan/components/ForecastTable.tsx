import { Card } from '../../../components/Card'
import type { Forecast, ForecastHour } from '../../../types/api'
import { formatLocalTime, formatTimeZoneLabel } from '../../../utils/format'
import { currentHourStart, displayNumber, HOURS_TO_SHOW, numeric } from '../utils/forecastHours'

type Props = {
  forecast: Forecast | null
  timezone?: string | null
  currentHourIndex?: number
}

function ForecastHeader() {
  return (
    <tr>
      <th scope="col">Local time</th>
      <th scope="col">PM2.5 (???g/m???)</th>
      <th scope="col">PM10 (???g/m???)</th>
      <th scope="col">NO2 (???g/m???)</th>
      <th scope="col">Temperature (???C)</th>
      <th scope="col">Wind (km/h)</th>
    </tr>
  )
}

function ForecastRows({ hours, timezone }: { hours: ForecastHour[]; timezone?: string | null }) {
  return (
    <tbody>
      {hours.map((hour, index) => (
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
  )
}

/**
 * Renders the accessible hourly-input table and its decorative bar chart.
 * @param forecast - Flat backend forecast; returns null when absent or empty.
 * @param timezone - Timezone used for local-time labels.
 * @param currentHourIndex - Optional explicit starting hour, otherwise derived from now.
 * @returns A Card with a chart alternative, or null when no hours are available.
 */
export function ForecastTable({ forecast, timezone, currentHourIndex }: Props) {
  if (!forecast || forecast.hours.length === 0) return null
  const start = currentHourStart(forecast.hours, {
    nowLabel: forecast.now_label,
    currentIndex: currentHourIndex,
  })
  const visibleHours = forecast.hours.slice(start, start + HOURS_TO_SHOW)
  const zoneLabel = formatTimeZoneLabel(timezone, forecast.timezone_defaulted)
  const tableSubtitle = `Accessible table of the hourly inputs used by this plan. Time zone: ${zoneLabel}.`

  return (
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
      <p className="muted">
        Graphical bars are decorative; the table below is the accessible equivalent.
      </p>
      <div className="table-wrap">
        <table className="data-table">
          <thead>
            <ForecastHeader />
          </thead>
          <ForecastRows hours={visibleHours} timezone={timezone} />
        </table>
      </div>
      <p className="muted">
        Values are modeled, not measured; this table is the chart alternative.
      </p>
    </Card>
  )
}

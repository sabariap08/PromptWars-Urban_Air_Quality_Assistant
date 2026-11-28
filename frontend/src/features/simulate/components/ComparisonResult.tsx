import type { ModeResult, Simulation } from '../../../types/api'
import { formatRange, titleCase } from '../../../utils/format'

function ModeCard({ mode }: { mode: ModeResult }) {
  return (
    <article className="recommendation" key={mode.mode}>
      <h3>
        {mode.rank}. {titleCase(mode.mode)}
      </h3>
      <p>{mode.note}</p>
      <dl className="facts">
        <div>
          <dt>Time</dt>
          <dd>{mode.time_min} min</dd>
        </div>
        <div>
          <dt>Exposure index</dt>
          <dd>{formatRange(mode.exposure)}</dd>
        </div>
        <div>
          <dt>CO2e</dt>
          <dd>{formatRange(mode.co2e_g, ' g')}</dd>
        </div>
      </dl>
    </article>
  )
}

/**
 * Displays backend-computed simulation ranges with assumptions and limitations.
 * @param result - Simulation response containing ranked modes and caveats.
 * @returns A comparison card with one article per mode.
 */
export function ComparisonResult({ result }: { result: Simulation }) {
  return (
    <section className="card">
      <h2>Comparison</h2>
      <div className="stack">
        {result.modes.map((mode) => (
          <ModeCard mode={mode} key={mode.mode} />
        ))}
      </div>
      <ul>
        {[...result.assumptions, ...result.limitations].map((note, index) => (
          <li key={index}>{note}</li>
        ))}
      </ul>
    </section>
  )
}

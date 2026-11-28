import { Card } from '../../../components/Card'
import type { Plan } from '../../../types/api'
import { formatRange } from '../../../utils/format'

type Props = { impact: Plan['impact'] }

/**
 * Displays bounded exposure and CO2e ranges with their stated caveats.
 * @param impact - Backend impact ledger containing ranges, assumptions and limitations.
 * @returns A card; missing ranges render as `not estimated` via `formatRange`.
 */
export function ImpactLedger({ impact }: Props) {
  return (
    <Card title="Impact ledger" subtitle="Ranges, never guaranteed savings.">
      <dl className="facts">
        <div>
          <dt>Baseline exposure index</dt>
          <dd>{formatRange(impact.baseline_exposure)}</dd>
        </div>
        <div>
          <dt>Plan exposure index</dt>
          <dd>{formatRange(impact.plan_exposure)}</dd>
        </div>
        <div>
          <dt>Relative change</dt>
          <dd>{formatRange(impact.relative_change)}</dd>
        </div>
        <div>
          <dt>CO2e avoided</dt>
          <dd>{formatRange(impact.co2e_avoided_g, ' g')}</dd>
        </div>
        <div>
          <dt>Weekly exposure saving</dt>
          <dd>{formatRange(impact.weekly_exposure_saving)}</dd>
        </div>
      </dl>
      <ul>
        {[...impact.assumptions, ...impact.limitations].map((note, index) => (
          <li key={index}>{note}</li>
        ))}
      </ul>
    </Card>
  )
}

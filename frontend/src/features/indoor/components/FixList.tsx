import type { IndoorFix } from '../../../types/api'
import { Card } from '../../../components/Card'

type Props = { fixes: IndoorFix[] }

/**
 * Lists triggered indoor source rules without claiming measured indoor AQI.
 * @param fixes - Backend-ranked fixes for the housing profile.
 * @returns A card listing fixes or an empty-state message.
 */
export function FixList({ fixes }: Props) {
  return (
    <Card title="Suggested fixes">
      {fixes.length ? (
        <div className="stack">
          {fixes.map((fix) => (
            <article className="recommendation" key={fix.rule_id}>
              <div className="row row--between">
                <h3>{fix.recommendation}</h3>
                <span className="pill">{fix.cost_tier} cost</span>
              </div>
              <p>
                Benefit: {fix.benefit} ? Effort: {fix.effort} ? Evidence: {fix.evidence_level}
              </p>
              <p className="muted">Source: {fix.source}</p>
              <p className="muted">Caveat: {fix.caveat}</p>
            </article>
          ))}
        </div>
      ) : (
        <p>No source rules triggered for this housing profile.</p>
      )}
    </Card>
  )
}

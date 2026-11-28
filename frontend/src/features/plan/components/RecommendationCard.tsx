import type { Recommendation } from '../../../types/api'
import { formatRange, formatTime, titleCase } from '../../../utils/format'

type Props = { item: Recommendation; onWhy: () => void }

function kindLabel(kind: Recommendation['kind']): string {
  return kind === 'keep' ? 'Keep' : titleCase(kind)
}

function confidenceMarker(confidence: Recommendation['confidence']): string {
  if (confidence === 'high') return '✓'
  if (confidence === 'medium') return '~'
  return '!'
}

function ImpactFacts({ item }: { item: Recommendation }) {
  const change = item.impact.relative_change
    ? `${formatRange(item.impact.relative_change, '')} relative change`
    : (item.impact.note ?? 'No quantified saving claimed.')
  return (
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
  )
}

function EvidenceDetails({ item }: { item: Recommendation }) {
  return (
    <details>
      <summary>Evidence and assumptions</summary>
      <p>
        <strong>Rule:</strong> {item.evidence.rule_id} ??? <strong>Provenance:</strong>{' '}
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
  )
}

/**
 * Renders one evidence-backed recommendation with its bounded impact figures.
 * @param item - Backend recommendation including evidence, assumptions and impact.
 * @param onWhy - Callback invoked by the "Why this recommendation?" button.
 * @returns An article; missing ranges and notes fall back to explicit unavailable text.
 */
export function RecommendationCard({ item, onWhy }: Props) {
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
      <ImpactFacts item={item} />
      <EvidenceDetails item={item} />
      <button type="button" className="link-button" onClick={onWhy}>
        Why this recommendation?
      </button>
    </article>
  )
}

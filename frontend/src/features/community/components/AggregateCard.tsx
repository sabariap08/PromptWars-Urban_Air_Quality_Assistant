import type { CommunitySummary } from '../../../types/api'

type Props = { summary: CommunitySummary }

/**
 * Displays the privacy-thresholded weekly action counts.
 * @param summary - Backend community aggregate.
 * @returns A card with visible counts or the backend's privacy message.
 */
export function AggregateCard({ summary }: Props) {
  return (
    <section className="card">
      <h2>Weekly aggregate</h2>
      <p>{summary.message || 'No aggregate is visible yet.'}</p>
      <ul>
        {Object.entries(summary.action_counts).map(([name, count]) => (
          <li key={name}>
            {name.replaceAll('_', ' ')}: {count}
          </li>
        ))}
      </ul>
      <p className="muted">Privacy threshold: {summary.threshold} contributors.</p>
    </section>
  )
}

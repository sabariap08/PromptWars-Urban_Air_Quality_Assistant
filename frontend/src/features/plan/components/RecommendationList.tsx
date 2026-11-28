import { Card } from '../../../components/Card'
import type { Recommendation, RecommendationKind } from '../../../types/api'
import { RecommendationCard } from './RecommendationCard'

const TOP_RECOMMENDATIONS = 6
const KIND_GROUPS: Array<{ key: string; label: string; kinds: RecommendationKind[] }> = [
  { key: 'indoor', label: 'Indoor', kinds: ['indoor', 'window'] },
  { key: 'commute', label: 'Commute', kinds: ['shift', 'commute'] },
  { key: 'community', label: 'Community', kinds: ['community'] },
  { key: 'other', label: 'Other', kinds: ['general', 'keep'] },
]

type Props = { recommendations: Recommendation[]; onWhy: (item: Recommendation) => void }

/**
 * Ranks the top actions and groups the remainder by kind.
 * @param recommendations - Backend-ranked recommendations.
 * @param onWhy - Callback opening the assistant for a selected action.
 * @returns A card with top cards and collapsible groups; empty groups are omitted.
 */
export function RecommendationList({ recommendations, onWhy }: Props) {
  const top = recommendations.slice(0, TOP_RECOMMENDATIONS)
  const rest = recommendations.slice(TOP_RECOMMENDATIONS)
  const grouped = KIND_GROUPS.map((group) => ({
    ...group,
    items: rest.filter((item) => group.kinds.includes(item.kind)),
  })).filter((group) => group.items.length > 0)

  return (
    <Card
      title="Ranked household actions"
      subtitle="Ordering and numbers are computed in Python; AI only explains."
    >
      <div className="stack">
        {top.map((item) => (
          <RecommendationCard key={item.item_id} item={item} onWhy={() => onWhy(item)} />
        ))}
        {grouped.length > 0 ? (
          <section aria-label="More recommendations" className="stack">
            <h3 className="muted">More recommendations</h3>
            {grouped.map((group) => (
              <details key={group.key} aria-label={group.label}>
                <summary>
                  {group.label} ({group.items.length})
                </summary>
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
  )
}

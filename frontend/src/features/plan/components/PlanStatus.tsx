import { Banner } from '../../../components/Banner'
import type { Forecast, Plan } from '../../../types/api'

type Props = { plan: Plan; forecast: Forecast | null }

/**
 * Shows whether the current plan relies on demo or low-confidence inputs.
 * @param plan - Generated plan whose status flags are inspected.
 * @param forecast - Optional forecast contributing its own demo and confidence flags.
 * @returns An informational or warning banner; it cannot fail for malformed flags.
 */
export function PlanStatus({ plan, forecast }: Props) {
  const demo = plan.status.demo_data === true || forecast?.demo === true
  const lowConfidence = plan.status.low_confidence === true || forecast?.low_confidence === true
  return (
    <Banner
      title={demo ? 'Demo data in use' : 'Modeled forecast in use'}
      tone={demo || lowConfidence ? 'warning' : 'info'}
    >
      {String(plan.data_notes.label ?? plan.aqi.label)}. Values are modeled, not measured.{' '}
      {plan.narration.mode === 'ai'
        ? 'AI wording was checked against backend numbers.'
        : 'Plain-language summary was generated without AI.'}
    </Banner>
  )
}

import { Card } from '../../components/Card'
import type { Forecast, Household, Plan, Recommendation } from '../../types/api'
import { AqiSummary } from './components/AqiSummary'
import { ForecastTable } from './components/ForecastTable'
import { ImpactLedger } from './components/ImpactLedger'
import { RecommendationList } from './components/RecommendationList'
import { PlanStatus } from './components/PlanStatus'

type Props = {
  plan: Plan
  forecast: Forecast | null
  household: Household
  onWhy: (item: Recommendation) => void
  currentHourIndex?: number
}

/**
 * Thin container composing the plan's status, context, forecast, actions and impact sections.
 * @param plan - Generated plan to display.
 * @param forecast - Optional modeled forecast backing the table and timezone labels.
 * @param household - Household supplying location context.
 * @param onWhy - Callback used by recommendation cards to open the assistant.
 * @param currentHourIndex - Optional explicit forecast start index for deterministic tests.
 * @returns The full plan view with bounded-claim messaging.
 */
export function PlanView({ plan, forecast, household, onWhy, currentHourIndex }: Props) {
  const timezone = forecast?.timezone ?? household.location.timezone
  return (
    <div className="stack">
      <PlanStatus plan={plan} forecast={forecast} />
      <AqiSummary plan={plan} forecast={forecast} household={household} />
      <ForecastTable forecast={forecast} timezone={timezone} currentHourIndex={currentHourIndex} />
      <RecommendationList recommendations={plan.recommendations} onWhy={onWhy} />
      <ImpactLedger impact={plan.impact} />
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

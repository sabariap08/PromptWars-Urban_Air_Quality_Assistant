import type { Forecast, Household, Plan, Recommendation } from '../../types/api'
import type { Tab } from '../../types/navigation'
import { PlanView } from '../../features/plan/PlanView'

type Props = {
  tab: Tab
  plan: Plan | null
  forecast: Forecast | null
  household: Household
  onWhy: (item: Recommendation) => void
}

/**
 * Hosts the plan tab panel and defers rendering until a plan exists.
 * @param tab - Active tab id used to hide this panel.
 * @param plan - Generated plan, or null while loading.
 * @param forecast - Optional forecast for the table.
 * @param household - Household supplying context.
 * @param onWhy - Assistant handoff callback.
 * @returns A labelled tabpanel with the PlanView when data is ready.
 */
export function PlanPanel({ tab, plan, forecast, household, onWhy }: Props) {
  return (
    <section id="panel-plan" role="tabpanel" aria-labelledby="tab-plan" hidden={tab !== 'plan'}>
      {plan ? (
        <PlanView plan={plan} forecast={forecast} household={household} onWhy={onWhy} />
      ) : null}
    </section>
  )
}

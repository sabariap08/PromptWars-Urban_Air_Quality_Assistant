import type { SavedSession } from '../hooks/useSession'
import type { Forecast, Household, Plan, Recommendation } from '../types/api'
import type { Tab } from '../types/navigation'
import { TabNav } from './TabNav'
import { AssistantPanel } from './panels/AssistantPanel'
import { CommunityPanel } from './panels/CommunityPanel'
import { IndoorPanel } from './panels/IndoorPanel'
import { PlanPanel } from './panels/PlanPanel'
import { SimulatorPanel } from './panels/SimulatorPanel'

type Props = {
  tab: Tab
  session: SavedSession
  household: Household
  forecast: Forecast | null
  plan: Plan | null
  question: string
  loading: boolean
  setTab: (tab: Tab) => void
  setQuestion: (question: string) => void
  onWhy: (item: Recommendation) => void
}

/**
 * Renders the tab navigation and all ready-state panels.
 * @param props - Active tab, loaded plan data, shared question and handlers.
 * @returns Tabbed panels with a polite loading notice; panels hide themselves when inactive.
 */
export function AppPanels({
  tab,
  session,
  household,
  forecast,
  plan,
  question,
  loading,
  setTab,
  setQuestion,
  onWhy,
}: Props) {
  return (
    <>
      <TabNav tab={tab} onSelect={setTab} />
      <main id="main-content" tabIndex={-1}>
        {loading ? (
          <p className="muted" role="status" aria-live="polite">
            Building a fresh plan from the latest forecast...
          </p>
        ) : null}
        <PlanPanel tab={tab} plan={plan} forecast={forecast} household={household} onWhy={onWhy} />
        <SimulatorPanel tab={tab} session={session} routines={household.routines} />
        <IndoorPanel tab={tab} household={household} />
        <CommunityPanel tab={tab} session={session} householdCode={household.community_code} />
        <AssistantPanel
          tab={tab}
          session={session}
          question={question}
          onQuestionChange={setQuestion}
        />
      </main>
    </>
  )
}

import { SimulatorView } from '../../features/simulate/SimulatorView'
import type { SavedSession } from '../../hooks/useSession'
import type { RoutineInput } from '../../types/api'
import type { Tab } from '../../types/navigation'

type Props = {
  tab: Tab
  session: SavedSession | null
  routines: RoutineInput[]
}

/**
 * Hosts the simulator tab panel for the active household.
 * @param tab - Active tab id used to hide this panel.
 * @param session - Saved household credentials.
 * @param routines - Household routines offered by the simulator.
 * @returns A labelled tabpanel, empty when no session is available.
 */
export function SimulatorPanel({ tab, session, routines }: Props) {
  return (
    <section
      id="panel-simulate"
      role="tabpanel"
      aria-labelledby="tab-simulate"
      hidden={tab !== 'simulate'}
    >
      {session ? (
        <SimulatorView householdId={session.id} token={session.token} routines={routines} />
      ) : null}
    </section>
  )
}

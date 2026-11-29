import { CommunityView } from '../../features/community/CommunityView'
import type { SavedSession } from '../../hooks/useSession'
import type { Tab } from '../../types/navigation'

type Props = {
  tab: Tab
  session: SavedSession | null
  householdCode: string | null
}

/**
 * Hosts the anonymous community pledge tab panel.
 * @param tab - Active tab id used to hide this panel.
 * @param session - Saved household credentials for pledges.
 * @param householdCode - Default community code for the household.
 * @returns A labelled tabpanel, empty when no session is available.
 */
export function CommunityPanel({ tab, session, householdCode }: Props) {
  return (
    <section
      id="panel-community"
      role="tabpanel"
      aria-labelledby="tab-community"
      hidden={tab !== 'community'}
    >
      {session ? (
        <CommunityView
          householdId={session.id}
          token={session.token}
          householdCode={householdCode}
          active={tab === 'community'}
        />
      ) : null}
    </section>
  )
}

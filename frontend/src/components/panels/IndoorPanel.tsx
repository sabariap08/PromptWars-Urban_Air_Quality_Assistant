import { IndoorView } from '../../features/indoor/IndoorView'
import type { Household } from '../../types/api'
import type { Tab } from '../../types/navigation'

type Props = { tab: Tab; household: Household }

/**
 * Hosts the indoor source-audit tab panel.
 * @param tab - Active tab id used to hide this panel.
 * @param household - Household whose housing profile is audited.
 * @returns A labelled tabpanel containing the IndoorView.
 */
export function IndoorPanel({ tab, household }: Props) {
  return (
    <section
      id="panel-indoor"
      role="tabpanel"
      aria-labelledby="tab-indoor"
      hidden={tab !== 'indoor'}
    >
      <IndoorView household={household} active={tab === 'indoor'} />
    </section>
  )
}

import { useEffect, type MutableRefObject } from 'react'
import { TABS, type Tab } from '../types/navigation'

type Params = {
  ready: boolean
  tab: Tab
  focusRequest: MutableRefObject<boolean>
}

/**
 * Synchronizes the browser title and transfers focus for programmatic section changes.
 * @param params - Ready state, active tab id, and pending focus request flag.
 */
export function useSectionAnnouncements({ ready, tab, focusRequest }: Params) {
  useEffect(() => {
    const label = TABS.find((item) => item.id === tab)?.label ?? 'Assistant'
    document.title = ready
      ? `${label} | Urban Air Quality Assistant`
      : 'Urban Air Quality Assistant'
  }, [ready, tab])

  useEffect(() => {
    if (!focusRequest.current) return
    focusRequest.current = false
    document.getElementById('main-content')?.focus()
  }, [ready, tab, focusRequest])
}

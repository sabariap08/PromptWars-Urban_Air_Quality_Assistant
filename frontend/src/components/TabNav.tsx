import { useRef, type KeyboardEvent } from 'react'
import { TABS, type Tab } from '../types/navigation'

type Props = { tab: Tab; onSelect: (tab: Tab) => void }

/**
 * Renders the app's tablist with left/right arrow keyboard navigation.
 * @param tab - Currently selected tab id.
 * @param onSelect - Callback applied on click or arrow-key selection.
 * @returns A labelled tablist; arrow keys wrap around and move focus.
 */
export function TabNav({ tab, onSelect }: Props) {
  const tabRefs = useRef<Array<HTMLButtonElement | null>>([])

  function onTabKeyDown(event: KeyboardEvent<HTMLButtonElement>, index: number) {
    if (event.key !== 'ArrowRight' && event.key !== 'ArrowLeft') return
    event.preventDefault()
    const dir = event.key === 'ArrowRight' ? 1 : -1
    const next = (index + dir + TABS.length) % TABS.length
    onSelect(TABS[next].id)
    tabRefs.current[next]?.focus()
  }

  return (
    <div className="tabs" role="tablist" aria-label="Sections">
      {TABS.map((item, index) => (
        <button
          key={item.id}
          ref={(el) => {
            tabRefs.current[index] = el
          }}
          id={`tab-${item.id}`}
          type="button"
          role="tab"
          aria-selected={tab === item.id}
          aria-controls={`panel-${item.id}`}
          tabIndex={tab === item.id ? 0 : -1}
          className={tab === item.id ? 'active' : ''}
          onClick={() => onSelect(item.id)}
          onKeyDown={(event) => onTabKeyDown(event, index)}
        >
          {item.label}
        </button>
      ))}
    </div>
  )
}

import { useRef, type KeyboardEvent } from 'react'
import { TABS, type Tab } from '../types/navigation'

type Props = { tab: Tab; onSelect: (tab: Tab) => void }

/**
 * Renders the app's tablist with arrow, Home and End keyboard navigation.
 * @param tab - Currently selected tab id.
 * @param onSelect - Callback applied on click or keyboard selection.
 * @returns A labelled tablist; arrow keys wrap around and Home/End jump to the ends.
 */
export function TabNav({ tab, onSelect }: Props) {
  const tabRefs = useRef(new Map<Tab, HTMLButtonElement>())

  function onTabKeyDown(event: KeyboardEvent<HTMLButtonElement>, index: number) {
    let next: number
    if (event.key === 'Home') next = 0
    else if (event.key === 'End') next = TABS.length - 1
    else if (event.key === 'ArrowRight') next = (index + 1) % TABS.length
    else if (event.key === 'ArrowLeft') next = (index - 1 + TABS.length) % TABS.length
    else return
    event.preventDefault()
    const target = TABS.at(next)
    if (!target) return
    onSelect(target.id)
    tabRefs.current.get(target.id)?.focus()
  }

  return (
    <div className="tabs" role="tablist" aria-label="Sections">
      {TABS.map((item, index) => (
        <button
          key={item.id}
          ref={(el) => {
            if (el) tabRefs.current.set(item.id, el)
            else tabRefs.current.delete(item.id)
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

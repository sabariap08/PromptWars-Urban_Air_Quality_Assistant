import type { ReactNode } from 'react'

type Props = {
  title: string
  children: ReactNode
  tone?: 'info' | 'warning' | 'success'
}

/**
 * Renders an accessible status or alert banner.
 * @param title - Short banner heading.
 * @param children - Explanatory content.
 * @param tone - Visual and ARIA tone; warnings use assertive alerts.
 * @returns A live-region banner; no failure modes.
 */
export function Banner({ title, children, tone = 'info' }: Props) {
  const role = tone === 'warning' ? 'alert' : 'status'
  const live = tone === 'warning' ? 'assertive' : 'polite'
  return (
    <div className={`banner banner--${tone}`} role={role} aria-live={live} aria-atomic="true">
      <strong>{title}</strong>
      <div>{children}</div>
    </div>
  )
}

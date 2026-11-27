import type { ReactNode } from 'react'

type Props = {
  title: string
  children: ReactNode
  tone?: 'info' | 'warning' | 'success'
}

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

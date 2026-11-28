import type { ReactNode } from 'react'

type Props = {
  title: string
  subtitle?: string
  children: ReactNode
}

/**
 * Renders a titled content section with an optional explanatory subtitle.
 * @param title - Heading text for the section.
 * @param subtitle - Optional muted supporting text.
 * @param children - Section content.
 * @returns A semantic card section; no failure modes.
 */
export function Card({ title, subtitle, children }: Props) {
  return (
    <section className="card">
      <header>
        <h2>{title}</h2>
        {subtitle ? <p className="muted">{subtitle}</p> : null}
      </header>
      {children}
    </section>
  )
}

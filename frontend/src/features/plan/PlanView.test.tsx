import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { PlanView } from './PlanView'
import { flatHour, forecast, household, plan } from '../../test/fixtures'
import type { Forecast, Recommendation } from '../../types/api'

function cellValues(): string[] {
  return screen.getAllByRole('cell').map((cell) => cell.textContent ?? '')
}

function hoursFrom(start: string, count: number, baseValue: number) {
  const startMs = Date.parse(start)
  return Array.from({ length: count }, (_, index) =>
    flatHour(new Date(startMs + index * 3_600_000).toISOString(), { pm2_5: baseValue + index }),
  )
}

function rec(
  overrides: Partial<Recommendation> & Pick<Recommendation, 'item_id' | 'kind' | 'rank' | 'action'>,
): Recommendation {
  return {
    member_id: 'adult-1',
    facts: {},
    evidence: {
      rule_id: `RULE-${overrides.item_id}`,
      sources: ['source'],
      provenance: 'modeled',
      fetched_at: '2026-11-27T00:00:00Z',
      assumptions: [],
    },
    assumptions: [],
    confidence: 'medium',
    impact: { note: 'No quantified saving claimed.' },
    ...overrides,
  }
}

describe('PlanView', () => {
  afterEach(() => {
    vi.useRealTimers()
  })

  it('shows only top recommendations and groups the rest by kind with keep support', async () => {
    const recommendations: Recommendation[] = [
      rec({ item_id: 'r1', kind: 'shift', rank: 1, action: 'Shift 1', confidence: 'high' }),
      rec({ item_id: 'r2', kind: 'commute', rank: 2, action: 'Commute 2' }),
      rec({ item_id: 'r3', kind: 'indoor', rank: 3, action: 'Indoor 3' }),
      rec({ item_id: 'r4', kind: 'window', rank: 4, action: 'Window 4' }),
      rec({ item_id: 'r5', kind: 'community', rank: 5, action: 'Community 5' }),
      rec({ item_id: 'r6', kind: 'keep', rank: 6, action: 'Keep 6', confidence: 'low' }),
      rec({ item_id: 'r7', kind: 'indoor', rank: 7, action: 'Indoor 7' }),
      rec({ item_id: 'r8', kind: 'commute', rank: 8, action: 'Commute 8' }),
    ]
    render(
      <PlanView
        plan={{ ...plan, recommendations }}
        forecast={forecast}
        household={household}
        onWhy={vi.fn()}
      />,
    )

    expect(screen.getByText(/Shift 1/)).toBeInTheDocument()
    expect(screen.getByText(/Keep 6/)).toBeInTheDocument()
    expect(screen.getAllByRole('group').length).toBeGreaterThan(0)
    const indoorGroup = screen.getByRole('group', { name: /Indoor/i })
    expect(indoorGroup.hasAttribute('open')).toBe(false)
    const summary = indoorGroup.querySelector('summary')
    if (!summary) throw new Error('no summary')
    await userEvent.click(summary)

    expect(indoorGroup.hasAttribute('open')).toBe(true)
    expect(screen.getByText(/Indoor 7/)).toBeInTheDocument()

    expect(within(indoorGroup).getAllByText(/Confidence:/i).length).toBeGreaterThan(0)
  })

  it('shows AQI window, outlook, timezone and defaulted warning in context', () => {
    const zoned: Forecast = {
      ...forecast,
      timezone: 'Asia/Kolkata',
      timezone_defaulted: true,
      aqi: { ...forecast.aqi, window_label: 'Next 24 hours' },
    }
    const withOutlook = {
      ...plan,
      data_notes: { ...plan.data_notes, outlook: 'Unhealthy through morning' },
    }
    render(<PlanView plan={withOutlook} forecast={zoned} household={household} onWhy={vi.fn()} />)

    expect(screen.getByText('Next 24 hours')).toBeInTheDocument()
    expect(screen.getByText('Unhealthy through morning')).toBeInTheDocument()
    expect(screen.getAllByText(/Asia\/Kolkata/).length).toBeGreaterThan(0)
    expect(screen.getByText(/Time zone was defaulted/i)).toBeInTheDocument()
  })

  it('shows ranked evidence-backed actions and can ask why', async () => {
    const onWhy = vi.fn()
    render(<PlanView plan={plan} forecast={forecast} household={household} onWhy={onWhy} />)
    expect(screen.getByText(/Ranked household actions/i)).toBeInTheDocument()
    expect(screen.getByText(/Move this activity to 07:30 IST/i)).toBeInTheDocument()
    expect(screen.getByText(/PLAN-SHIFT-SHIFT/)).toBeInTheDocument()
    await userEvent.click(screen.getAllByRole('button', { name: /Why this recommendation/i })[0])
    expect(onWhy).toHaveBeenCalledWith(plan.recommendations[0])
  })

  it('renders numeric PM2.5 from a flat backend hour', () => {
    const flat: Forecast = {
      ...forecast,
      hours: [flatHour('2026-11-27T04:00:00Z', { pm2_5: 173.4 })],
    }
    render(<PlanView plan={plan} forecast={flat} household={household} onWhy={vi.fn()} />)
    expect(cellValues()[0]).toBe('173.4')
  })

  it('starts the table at a provided current index instead of yesterday', () => {
    const hours = hoursFrom('2026-11-26T20:00:00Z', 10, 100)
    render(
      <PlanView
        plan={plan}
        forecast={{ ...forecast, hours }}
        household={household}
        onWhy={vi.fn()}
        currentHourIndex={8}
      />,
    )
    expect(screen.getAllByRole('rowheader')).toHaveLength(2)
    expect(cellValues()).toContain('108')
  })

  it('derives the current hour from timestamps at or before now', () => {
    vi.useFakeTimers({ toFake: ['Date'] })
    vi.setSystemTime(new Date('2026-11-27T03:30:00Z'))
    const hours = hoursFrom('2026-11-26T19:00:00Z', 10, 10)
    render(
      <PlanView
        plan={plan}
        forecast={{ ...forecast, hours }}
        household={household}
        onWhy={vi.fn()}
      />,
    )
    expect(cellValues()).toContain('18')
  })

  it('uses now_label to select the current hour', () => {
    vi.useFakeTimers({ toFake: ['Date'] })
    vi.setSystemTime(new Date('2026-11-27T03:30:00Z'))
    const hours = hoursFrom('2026-11-26T19:00:00Z', 10, 200)
    render(
      <PlanView
        plan={plan}
        forecast={{ ...forecast, hours, now_label: hours[5].timestamp }}
        household={household}
        onWhy={vi.fn()}
      />,
    )
    expect(cellValues()[0]).toBe('205')
  })

  it('falls back to the last eight hours when every hour is still in the future', () => {
    vi.useFakeTimers({ toFake: ['Date'] })
    vi.setSystemTime(new Date('2026-11-30T00:00:00Z'))
    const hours = hoursFrom('2026-12-01T00:00:00Z', 10, 50)
    render(
      <PlanView
        plan={plan}
        forecast={{ ...forecast, hours }}
        household={household}
        onWhy={vi.fn()}
      />,
    )
    expect(screen.getAllByRole('rowheader')).toHaveLength(8)
    expect(cellValues()[0]).toBe('52')
  })

  it('labels local time with a timezone abbreviation', () => {
    const zoned: Forecast = {
      ...forecast,
      timezone: 'Asia/Kolkata',
      timezone_defaulted: true,
      hours: [flatHour('2026-11-27T00:00:00Z')],
    }
    render(<PlanView plan={plan} forecast={zoned} household={household} onWhy={vi.fn()} />)
    expect(screen.getByRole('rowheader')).toHaveTextContent(/IST/)
  })

  it('uses the household timezone when the forecast has none', () => {
    const zonedHousehold = {
      ...household,
      location: { ...household.location, timezone: 'Asia/Kolkata' },
    }
    render(
      <PlanView
        plan={plan}
        forecast={{ ...forecast, hours: [flatHour('2026-11-27T00:00:00Z')] }}
        household={zonedHousehold}
        onWhy={vi.fn()}
      />,
    )
    expect(screen.getByRole('rowheader')).toHaveTextContent(/IST/)
  })
})

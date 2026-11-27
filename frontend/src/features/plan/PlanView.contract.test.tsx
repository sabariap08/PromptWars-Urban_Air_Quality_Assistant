import { render, screen, within } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import apiForecast from '../../test/fixtures/air_forecast.json'
import { household, plan } from '../../test/fixtures'
import type { Forecast } from '../../types/api'
import { PlanView } from './PlanView'

describe('backend forecast contract', () => {
  it('uses flat hourly fields and renders real backend values', () => {
    const forecast = apiForecast as Forecast
    expect(forecast.hours[0]).toHaveProperty('pm2_5')
    expect(forecast.hours[0]).not.toHaveProperty('values')

    render(<PlanView plan={plan} forecast={forecast} household={household} onWhy={vi.fn()} />)
    const table = screen.getByRole('table')
    expect(within(table).queryByText('n/a')).not.toBeInTheDocument()
    expect(within(table).getAllByRole('row').length).toBeGreaterThan(1)
  })
})

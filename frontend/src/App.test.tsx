import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { axe } from 'vitest-axe'
import { App } from './App'

function json(body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status: 200,
    headers: { 'Content-Type': 'application/json' },
  })
}

function statusResponse(): Response {
  return json({
    app_env: 'demo',
    database: 'memory',
    ai: 'fallback',
    air_provider: 'Open-Meteo',
    last_forecast_age_minutes: null,
    demo_mode: true,
  })
}

describe('App', () => {
  beforeEach(() => {
    window.sessionStorage.clear()
  })
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('opens on onboarding with bounded-claim messaging and demo status', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(statusResponse()))
    render(<App />)
    expect(
      screen.getByRole('heading', { name: /Urban Air Quality Assistant/i }),
    ).toBeInTheDocument()
    expect(screen.getByText(/Decision support, not medical advice/i)).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: /Where should we plan for/i })).toBeInTheDocument()
    await waitFor(() => expect(screen.getByText('demo mode')).toBeInTheDocument())
  })

  it('has skip link and tab semantics and avoids refetch on tab change', async () => {
    const household = {
      id: 'h1',
      token: 't1',
      location: { display_name: 'Delhi', lat: 28.6, lon: 77.2, timezone: 'Asia/Kolkata' },
      members: [{ id: 'adult-1', age_band: 'adult', sensitive: false }],
      routines: [
        {
          id: 'r1',
          member_id: 'adult-1',
          activity: 'work_commute',
          duration_min: 30,
          usual_start: '09:00',
          window_start: '08:00',
          window_end: '10:00',
          mode: 'walk',
          distance_km: 1,
          flexible: true,
        },
      ],
      housing: {
        ventilation: 'sometimes',
        gaps: false,
        cooking_fuel: 'lpg',
        cooking_exhaust: false,
        incense_or_coils: false,
        dry_sweeping: false,
        heating_type: 'none',
        purifier: false,
        indoor_smoking: false,
      },
      community_code: null,
      created_at: '2026-11-27T00:00:00Z',
      updated_at: '2026-11-27T00:00:00Z',
      last_seen_at: '2026-11-27T00:00:00Z',
    }
    const forecast = {
      location: {},
      fetched_at: '2026-11-27T00:00:00Z',
      provenance: 'modeled',
      source: 'Open-Meteo',
      completeness: 1,
      stale: false,
      data_age_minutes: 1,
      demo: false,
      low_confidence: false,
      aqi: {
        value: 100,
        category: 'Moderate',
        category_code: 'moderate',
        dominant_pollutant: 'pm2_5',
        label: 'AQI',
        window_label: 'Next 24 hours',
        sub_indices: {},
        window_end: '2026-11-28T00:00:00Z',
        pollutants_used: 1,
        completeness: 1,
        reasons: [],
      },
      hours: [
        {
          timestamp: '2026-11-27T00:00:00Z',
          pm2_5: 10,
          pm10: 20,
          nitrogen_dioxide: 1,
          sulphur_dioxide: 1,
          ozone: 1,
          carbon_monoxide: 1,
          temperature_2m: 20,
          relative_humidity_2m: 50,
          wind_speed_10m: 5,
          boundary_layer_height: 100,
        },
      ],
      warnings: [],
      timezone: 'Asia/Kolkata',
    }
    const plan = {
      id: 'p1',
      household_id: 'h1',
      generated_at: '2026-11-27T00:00:00Z',
      location: {},
      data_notes: { label: 'AQI', outlook: 'Stable' },
      aqi: forecast.aqi,
      recommendations: [],
      impact: {
        baseline_exposure: { low: 1, high: 2 },
        plan_exposure: { low: 1, high: 2 },
        relative_change: { low: 0, high: 0 },
        co2e_avoided_g: { low: 0, high: 0 },
        weekly_exposure_saving: { low: 0, high: 0 },
        uncertain_benefit: false,
        assumptions: [],
        limitations: [],
      },
      narration: {
        summary: 'ok',
        items: [],
        caveats: [],
        followups: [],
        mode: 'fallback',
        reason_code: null,
      },
      status: {},
    }
    const fetchMock = vi.fn(async (url: string) => {
      if (url.endsWith('/status')) return statusResponse()
      if (url.includes('/households/h1/plan')) return json(plan)
      if (url.includes('/households/h1')) return json(household)
      if (url.includes('/air/forecast')) return json(forecast)
      return json({})
    })
    vi.stubGlobal('fetch', fetchMock)
    window.sessionStorage.setItem('uaa.household', 'h1')
    window.sessionStorage.setItem('uaa.token', 't1')
    render(<App />)

    await waitFor(() =>
      expect(screen.getByRole('tablist', { name: /Sections/i })).toBeInTheDocument(),
    )
    expect(screen.getByRole('link', { name: /Skip to content/i })).toHaveAttribute(
      'href',
      '#main-content',
    )
    expect(screen.getByRole('tab', { name: 'Today' })).toHaveAttribute('aria-selected', 'true')
    expect(screen.getAllByRole('tabpanel', { hidden: true }).length).toBeGreaterThan(1)

    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(4))
    expect(fetchMock.mock.calls.map((call) => call[0])).toEqual([
      '/api/v1/status',
      '/api/v1/households/h1',
      '/api/v1/air/forecast?lat=28.6&lon=77.2',
      '/api/v1/households/h1/plan',
    ])
    await userEvent.click(screen.getByRole('tab', { name: 'Simulator', hidden: true }))
    expect(screen.getByRole('tab', { name: 'Simulator', hidden: true })).toHaveAttribute(
      'aria-selected',
      'true',
    )
    await Promise.resolve()
    expect(fetchMock).toHaveBeenCalledTimes(4)

    const auditCalls = () =>
      fetchMock.mock.calls.filter(([url]) => String(url).includes('/indoor/audit'))
    await userEvent.click(screen.getByRole('tab', { name: 'Indoor', hidden: true }))
    await waitFor(() => expect(auditCalls()).toHaveLength(1))
    await userEvent.click(screen.getByRole('tab', { name: 'Today', hidden: true }))
    await userEvent.click(screen.getByRole('tab', { name: 'Indoor', hidden: true }))
    expect(auditCalls()).toHaveLength(1)

    const results = await axe(document.body, { rules: { 'color-contrast': { enabled: false } } })
    expect(results.violations.filter((v) => v.id !== 'region')).toEqual([])
  })
})

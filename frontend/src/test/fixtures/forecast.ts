import type { Forecast, ForecastHour } from '../../types/api'

/**
 * Builds a flat backend forecast hour for tests.
 * @param timestamp - ISO timestamp for the hour.
 * @param overrides - Optional flat field overrides.
 * @returns A complete ForecastHour with deterministic defaults.
 */
export function flatHour(timestamp: string, overrides: Partial<ForecastHour> = {}): ForecastHour {
  return {
    timestamp,
    suspect: [],
    pm2_5: 96,
    pm10: 104,
    nitrogen_dioxide: 28,
    sulphur_dioxide: 12,
    ozone: 45,
    carbon_monoxide: 620,
    temperature_2m: 12,
    relative_humidity_2m: 64,
    wind_speed_10m: 4,
    boundary_layer_height: 520,
    ...overrides,
  }
}

export const forecast: Forecast = {
  location: {},
  fetched_at: '2026-11-27T00:00:00Z',
  provenance: 'modeled',
  source: 'Open-Meteo',
  completeness: 1,
  stale: false,
  data_age_minutes: 2,
  demo: false,
  low_confidence: false,
  aqi: {
    value: 142,
    category: 'Poor',
    category_code: 'poor',
    dominant_pollutant: 'pm2_5',
    label: 'CPCB-style AQI, indicative (modeled)',
    window_label: 'Next 24 hours',
    sub_indices: {},
    window_end: '2026-11-28T00:00:00Z',
    pollutants_used: 6,
    completeness: 1,
    reasons: [],
  },
  hours: [
    flatHour('2026-11-27T00:00:00Z', { pm2_5: 96, temperature_2m: 12, wind_speed_10m: 4 }),
    flatHour('2026-11-27T01:00:00Z', { pm2_5: 104, temperature_2m: 11, wind_speed_10m: 3 }),
  ],
  warnings: [],
  timezone: 'Asia/Kolkata',
  timezone_defaulted: false,
}

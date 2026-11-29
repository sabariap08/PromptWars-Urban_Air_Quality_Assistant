import { afterEach, describe, expect, it, vi } from 'vitest'
import {
  formatLocalTime,
  formatRange,
  formatTime,
  formatTimeZoneLabel,
  titleCase,
  trimNumber,
} from './format'

afterEach(() => {
  vi.restoreAllMocks()
})

describe('format helpers', () => {
  it('formats ranges and trims non-finite numbers', () => {
    expect(formatRange(null)).toBe('not estimated')
    expect(formatRange({ low: 1, high: 1 }, ' g')).toBe('1 g')
    expect(formatRange({ low: 1, high: 2.345 }, ' g')).toBe('1-2.35 g')
    expect(trimNumber(Number.POSITIVE_INFINITY)).toBe('n/a')
    expect(trimNumber(Number.NaN)).toBe('n/a')
  })

  it('falls back gracefully for timestamps and timezone labels', () => {
    expect(formatTime('not-a-date')).toBe('not-a-date')
    expect(formatTime('2026-11-27T00:00:00Z')).not.toBe('2026-11-27T00:00:00Z')
    expect(formatTimeZoneLabel(null)).toBe('local time (timezone unknown)')
    expect(formatTimeZoneLabel('Asia/Kolkata')).toMatch(/^Asia\/Kolkata/)
    expect(formatTimeZoneLabel('Asia/Kolkata', true)).toMatch(/timezone defaulted$/)
    expect(formatTimeZoneLabel('Not/AZone')).toBe('Not/AZone')

    expect(formatLocalTime('bad')).toBe('bad')
    expect(formatLocalTime('2026-11-27T00:00:00Z')).toMatch(/\d/)
    expect(formatLocalTime('2026-11-27T00:00:00Z', 'Asia/Kolkata')).toMatch(/\d/)
    expect(formatLocalTime('2026-11-27T00:00:00Z', 'Etc/GMT+5')).toMatch(/GMT/)
    expect(formatLocalTime('2026-11-27T00:00:00Z', 'Not/AZone')).toBe(
      formatTime('2026-11-27T00:00:00Z'),
    )
  })

  it('title-cases identifiers', () => {
    expect(titleCase('work_commute')).toBe('Work Commute')
  })
})

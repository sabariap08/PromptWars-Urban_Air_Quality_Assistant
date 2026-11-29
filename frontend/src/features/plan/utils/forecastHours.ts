import type { ForecastHour } from '../../../types/api'

export const HOURS_TO_SHOW = 8

function lastIndexAtOrBefore(hours: ForecastHour[], timeMs: number): number {
  let found = -1
  hours.forEach((hour, index) => {
    const timestamp = Date.parse(hour.timestamp)
    if (!Number.isNaN(timestamp) && timestamp <= timeMs) found = index
  })
  return found
}

function isoTimestampPrefix(label: string): string | undefined {
  const shaped = label.length >= 16 && label[4] === '-' && label[7] === '-' && label[10] === 'T'
  return shaped ? label.slice(0, 19) : undefined
}

function indexFromNowLabel(hours: ForecastHour[], nowLabel?: string | null): number {
  if (!nowLabel) return -1
  const exact = hours.findIndex((hour) => hour.timestamp === nowLabel)
  if (exact >= 0) return exact
  const iso = isoTimestampPrefix(nowLabel)
  for (const candidate of [nowLabel, iso]) {
    if (!candidate) continue
    const parsed = Date.parse(candidate)
    if (Number.isNaN(parsed)) continue
    const index = lastIndexAtOrBefore(hours, parsed)
    if (index >= 0) return index
  }
  return -1
}

/**
 * Selects the first forecast hour to display.
 * @param hours - Flat backend forecast hours.
 * @param options - Optional explicit index, backend now label, or current time.
 * @returns A clamped start index; falls back to the final eight hours when no hour is at or before now.
 */
export function currentHourStart(
  hours: ForecastHour[],
  options: { nowLabel?: string | null; currentIndex?: number; nowMs?: number } = {},
): number {
  const provided = options.currentIndex
  if (typeof provided === 'number' && Number.isInteger(provided)) {
    return Math.max(0, Math.min(provided, hours.length - 1))
  }
  const labelled = indexFromNowLabel(hours, options.nowLabel)
  if (labelled >= 0) return labelled
  const derived = lastIndexAtOrBefore(hours, options.nowMs ?? Date.now())
  if (derived >= 0) return derived
  return Math.max(0, hours.length - HOURS_TO_SHOW)
}

/**
 * Formats a numeric forecast value for the accessible table.
 * @param value - Backend value, which may be null or non-finite.
 * @param suffix - Optional unit appended to finite numbers.
 * @returns A trimmed number with suffix, `n/a` otherwise.
 */
export function displayNumber(value: unknown, suffix = ''): string {
  return typeof value === 'number' && Number.isFinite(value)
    ? `${Number(value.toFixed(1)).toString()}${suffix}`
    : 'n/a'
}

/**
 * Converts a nullable forecast value into a finite chart height input.
 * @param value - Backend value, which may be null or non-finite.
 * @returns The value when finite, otherwise zero.
 */
export function numeric(value: unknown): number {
  return typeof value === 'number' && Number.isFinite(value) ? value : 0
}

import type { Range } from '../types/api'

export function formatRange(range: Range | null | undefined, suffix = ''): string {
  if (!range) return 'not estimated'
  const low = trimNumber(range.low)
  const high = trimNumber(range.high)
  return low === high ? `${low}${suffix}` : `${low}-${high}${suffix}`
}

export function trimNumber(value: number): string {
  if (!Number.isFinite(value)) return 'n/a'
  return Number(value.toFixed(2)).toString()
}

export function formatTime(value: string): string {
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString()
}

function timezoneAbbreviation(timezone?: string | null): string | null {
  if (!timezone) return null
  try {
    const parts = new Intl.DateTimeFormat('en-US', {
      timeZone: timezone,
      timeZoneName: 'short',
      hour: '2-digit',
    }).formatToParts(new Date())
    const tz = parts.find((part) => part.type === 'timeZoneName')?.value ?? null
    return tz && !/GMT[+-]/.test(tz) ? tz : tz
  } catch {
    return null
  }
}

export function formatTimeZoneLabel(timezone?: string | null, defaulted?: boolean): string {
  if (!timezone) return 'local time (timezone unknown)'
  const abbr = timezoneAbbreviation(timezone)
  const label = abbr ? `${timezone} (${abbr})` : timezone
  return defaulted ? `${label}, timezone defaulted` : label
}

export function formatLocalTime(value: string, timezone?: string | null): string {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  const options: Intl.DateTimeFormatOptions = {
    hour: '2-digit',
    minute: '2-digit',
    hourCycle: 'h23',
    timeZoneName: 'short',
  }
  const attempt = (locale?: string): string | null => {
    try {
      return new Intl.DateTimeFormat(locale, timezone ? { ...options, timeZone: timezone } : options).format(date)
    } catch {
      return null
    }
  }
  const preferred = attempt()
  if (preferred && !/GMT[+-]/.test(preferred)) return preferred
  const fallback = attempt('en-IN')
  if (fallback && !/GMT[+-]/.test(fallback)) return fallback
  return preferred ?? fallback ?? formatTime(value)
}

export function titleCase(value: string): string {
  return value.replaceAll('_', ' ').replace(/\b\w/g, (letter) => letter.toUpperCase())
}

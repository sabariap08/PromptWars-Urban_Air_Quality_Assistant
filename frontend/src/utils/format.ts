import type { Range } from '../types/api'

/**
 * Formats a modeled range as a single value or bounded interval.
 * @param range - Backend range, possibly absent.
 * @param suffix - Optional unit suffix.
 * @returns Trimmed range text or `not estimated`.
 */
export function formatRange(range: Range | null | undefined, suffix = ''): string {
  if (!range) return 'not estimated'
  const low = trimNumber(range.low)
  const high = trimNumber(range.high)
  return low === high ? `${low}${suffix}` : `${low}-${high}${suffix}`
}

/**
 * Removes insignificant trailing decimals from a finite number.
 * @param value - Number to trim.
 * @returns Trimmed decimal string or `n/a` for non-finite values.
 */
export function trimNumber(value: number): string {
  if (!Number.isFinite(value)) return 'n/a'
  return Number(value.toFixed(2)).toString()
}

/**
 * Converts an ISO timestamp to a locale string.
 * @param value - Timestamp text from the backend.
 * @returns Localized time or the original text when unparseable.
 */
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

/**
 * Describes a timezone with its abbreviation and defaulting state.
 * @param timezone - IANA timezone name, if known.
 * @param defaulted - Whether the backend guessed the timezone.
 * @returns Human-readable timezone label.
 */
export function formatTimeZoneLabel(timezone?: string | null, defaulted?: boolean): string {
  if (!timezone) return 'local time (timezone unknown)'
  const abbr = timezoneAbbreviation(timezone)
  const label = abbr ? `${timezone} (${abbr})` : timezone
  return defaulted ? `${label}, timezone defaulted` : label
}

/**
 * Formats a timestamp as 24-hour local time with a timezone abbreviation.
 * @param value - Timestamp text from the backend.
 * @param timezone - Optional IANA timezone used for formatting.
 * @returns Local time text, falling back to locale or raw text when formatting fails.
 */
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
      return new Intl.DateTimeFormat(
        locale,
        timezone ? { ...options, timeZone: timezone } : options,
      ).format(date)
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

/**
 * Converts snake_case identifiers into human-readable title case.
 * @param value - Identifier text.
 * @returns Title-cased text.
 */
export function titleCase(value: string): string {
  return value.replaceAll('_', ' ').replace(/\b\w/g, (letter) => letter.toUpperCase())
}

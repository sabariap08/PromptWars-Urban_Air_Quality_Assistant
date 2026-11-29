import { describe, expect, it } from 'vitest'
import { validateHouseholdDraft } from './validateHouseholdDraft'

const base = {
  displayName: 'Delhi',
  lat: '28.6',
  lon: '77.2',
  members: [{ id: 'adult-1', age_band: 'adult' as const, sensitive: false }],
  routines: [
    {
      id: 'r1',
      member_id: 'adult-1',
      activity: 'work_commute' as const,
      duration_min: 30,
      usual_start: '09:00',
      window_start: '08:00',
      window_end: '10:00',
      mode: 'walk' as const,
      distance_km: 1,
      flexible: true,
    },
  ],
  housing: {
    ventilation: 'sometimes' as const,
    gaps: false,
    cooking_fuel: 'lpg' as const,
    cooking_exhaust: false,
    incense_or_coils: false,
    dry_sweeping: false,
    heating_type: 'none' as const,
    purifier: false,
    indoor_smoking: false,
  },
  communityCode: '',
}

describe('validateHouseholdDraft', () => {
  it('accepts a valid draft', () => {
    const result = validateHouseholdDraft(base)
    expect(result.ok).toBe(true)
    if (result.ok) expect(result.value.location.display_name).toBe('Delhi')
  })
  it.each([
    ['out-of-range', '999', base.lon],
    ['blank latitude', '', base.lon],
    ['blank longitude', base.lat, ''],
    ['whitespace', '   ', '77.2'],
  ])('rejects %s coordinates', (_label, lat, lon) => {
    const result = validateHouseholdDraft({ ...base, lat, lon })
    expect(result.ok).toBe(false)
  })
  it('rejects duplicate member ids', () => {
    const result = validateHouseholdDraft({
      ...base,
      members: [base.members[0], { ...base.members[0] }],
    })
    expect(result).toMatchObject({
      ok: false,
      errors: [{ field: 'members', code: 'MEMBER_IDS', message: /unique short name/ }],
    })
  })
  it('rejects bad routine time', () => {
    const result = validateHouseholdDraft({
      ...base,
      routines: [{ ...base.routines[0], usual_start: '9:00' }],
    })
    expect(result).toMatchObject({
      ok: false,
      errors: [{ field: 'routines', code: 'ROUTINE_TIME', message: /HH:MM/ }],
    })
  })
  it('rejects bad community code', () => {
    const result = validateHouseholdDraft({ ...base, communityCode: 'bad code!' })
    expect(result).toMatchObject({
      ok: false,
      errors: [{ field: 'community', code: 'COMMUNITY_CODE', message: /Community code/ }],
    })
  })
})

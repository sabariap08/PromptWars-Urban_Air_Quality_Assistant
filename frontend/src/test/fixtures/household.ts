import type { Household } from '../../types/api'

export const household: Household = {
  id: 'h-1',
  token: 'secret-token',
  location: { display_name: 'Delhi', lat: 28.6, lon: 77.2, timezone: 'Asia/Kolkata' },
  members: [{ id: 'adult-1', age_band: 'adult', sensitive: false }],
  routines: [
    {
      id: 'r1',
      member_id: 'adult-1',
      activity: 'work_commute',
      duration_min: 45,
      usual_start: '09:00',
      window_start: '07:00',
      window_end: '11:00',
      mode: 'car',
      distance_km: 6,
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
  community_code: 'Green4U',
  created_at: '2026-11-27T00:00:00Z',
  updated_at: '2026-11-27T00:00:00Z',
  last_seen_at: '2026-11-27T00:00:00Z',
}

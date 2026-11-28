import { useState } from 'react'
import type { Household, HouseholdInput, MemberInput, RoutineInput } from '../../../types/api'

const defaultHousing: HouseholdInput['housing'] = {
  ventilation: 'sometimes',
  gaps: false,
  cooking_fuel: 'lpg',
  cooking_exhaust: false,
  incense_or_coils: false,
  dry_sweeping: false,
  heating_type: 'none',
  purifier: false,
  indoor_smoking: false,
}
const defaultMembers: MemberInput[] = [
  { id: 'adult-1', age_band: 'adult', sensitive: false },
  { id: 'child-1', age_band: 'child', sensitive: false },
]
const defaultRoutines: RoutineInput[] = [
  {
    id: 'commute-1',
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
  {
    id: 'play-1',
    member_id: 'child-1',
    activity: 'outdoor_play',
    duration_min: 60,
    usual_start: '16:00',
    window_start: '06:00',
    window_end: '20:00',
    mode: 'walk',
    distance_km: 0,
    flexible: true,
  },
]

function withDefault<T>(value: T | null | undefined, fallback: T): T {
  return value ?? fallback
}

function draftDefaults(existing: Household | null) {
  if (!existing) {
    return {
      displayName: 'Delhi',
      lat: '28.6139',
      lon: '77.209',
      members: defaultMembers,
      routines: defaultRoutines,
      housing: defaultHousing,
      communityCode: '',
    }
  }
  return {
    displayName: withDefault(existing.location.display_name, 'Delhi'),
    lat: String(withDefault(existing.location.lat, 28.6139)),
    lon: String(withDefault(existing.location.lon, 77.209)),
    members: withDefault(existing.members, defaultMembers),
    routines: withDefault(existing.routines, defaultRoutines),
    housing: withDefault(existing.housing, defaultHousing),
    communityCode: withDefault(existing.community_code, ''),
  }
}

/**
 * Creates editable state for a household draft, optionally seeded from an existing household.
 * @param existing - Household to copy, or null for defaults.
 * @returns Draft values and setters; missing household fields fall back to defaults.
 */
export function useHouseholdDraft(existing: Household | null) {
  const initial = draftDefaults(existing)
  const [displayName, setDisplayName] = useState(initial.displayName)
  const [lat, setLat] = useState(initial.lat)
  const [lon, setLon] = useState(initial.lon)
  const [members, setMembers] = useState<MemberInput[]>(initial.members)
  const [routines, setRoutines] = useState<RoutineInput[]>(initial.routines)
  const [housing, setHousing] = useState<HouseholdInput['housing']>(initial.housing)
  const [communityCode, setCommunityCode] = useState(initial.communityCode)

  return {
    displayName,
    setDisplayName,
    lat,
    setLat,
    lon,
    setLon,
    members,
    setMembers,
    routines,
    setRoutines,
    housing,
    setHousing,
    communityCode,
    setCommunityCode,
  }
}

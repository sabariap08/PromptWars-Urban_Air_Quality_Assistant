import { useState } from 'react'
import type { Household, HouseholdInput, MemberInput, RoutineInput } from '../../../types/api'

const defaultHousing: HouseholdInput['housing'] = {
  ventilation: 'sometimes', gaps: false, cooking_fuel: 'lpg', cooking_exhaust: false,
  incense_or_coils: false, dry_sweeping: false, heating_type: 'none', purifier: false, indoor_smoking: false,
}
const defaultMembers: MemberInput[] = [
  { id: 'adult-1', age_band: 'adult', sensitive: false },
  { id: 'child-1', age_band: 'child', sensitive: false },
]
const defaultRoutines: RoutineInput[] = [
  { id: 'commute-1', member_id: 'adult-1', activity: 'work_commute', duration_min: 45, usual_start: '09:00', window_start: '07:00', window_end: '11:00', mode: 'car', distance_km: 6, flexible: true },
  { id: 'play-1', member_id: 'child-1', activity: 'outdoor_play', duration_min: 60, usual_start: '16:00', window_start: '06:00', window_end: '20:00', mode: 'walk', distance_km: 0, flexible: true },
]

export function useHouseholdDraft(existing: Household | null) {
  const [displayName, setDisplayName] = useState(existing?.location.display_name ?? 'Delhi')
  const [lat, setLat] = useState(String(existing?.location.lat ?? 28.6139))
  const [lon, setLon] = useState(String(existing?.location.lon ?? 77.209))
  const [members, setMembers] = useState<MemberInput[]>(existing?.members ?? defaultMembers)
  const [routines, setRoutines] = useState<RoutineInput[]>(existing?.routines ?? defaultRoutines)
  const [housing, setHousing] = useState<HouseholdInput['housing']>(existing?.housing ?? defaultHousing)
  const [communityCode, setCommunityCode] = useState(existing?.community_code ?? '')

  return {
    displayName, setDisplayName, lat, setLat, lon, setLon,
    members, setMembers, routines, setRoutines, housing, setHousing, communityCode, setCommunityCode,
  }
}

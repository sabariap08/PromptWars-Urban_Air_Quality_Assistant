import type { HouseholdInput } from '../../../types/api'

const TIME = /^([01]\d|2[0-3]):[0-5]\d$/

export type ValidationResult = { ok: true; value: HouseholdInput } | { ok: false; error: string }

export function validateHouseholdDraft(input: {
  displayName: string
  lat: string
  lon: string
  members: HouseholdInput['members']
  routines: HouseholdInput['routines']
  housing: HouseholdInput['housing']
  communityCode: string
}): ValidationResult {
  const latitude = Number(input.lat)
  const longitude = Number(input.lon)
  if (!input.displayName.trim() || !Number.isFinite(latitude) || !Number.isFinite(longitude)) {
    return { ok: false, error: 'Enter a place name and valid coordinates.' }
  }
  if (Math.abs(latitude) > 90 || Math.abs(longitude) > 180) {
    return { ok: false, error: 'Coordinates are outside valid ranges.' }
  }
  if (input.members.length < 1 || input.members.length > 4) {
    return { ok: false, error: 'Use between 1 and 4 household members.' }
  }
  const ids = input.members.map((member) => member.id.trim())
  if (ids.some((id) => !id) || new Set(ids).size !== ids.length) {
    return { ok: false, error: 'Every member needs a unique short name.' }
  }
  if (input.routines.length > 12) {
    return { ok: false, error: 'Use at most 12 routines.' }
  }
  for (const routine of input.routines) {
    if (!ids.includes(routine.member_id.trim())) {
      return { ok: false, error: `Routine ${routine.id} references an unknown member.` }
    }
    if (![routine.usual_start, routine.window_start, routine.window_end].every((time) => TIME.test(time))) {
      return { ok: false, error: `Routine ${routine.id} times must use HH:MM.` }
    }
  }
  if (input.communityCode && !/^[A-Za-z0-9_-]{4,24}$/.test(input.communityCode)) {
    return { ok: false, error: 'Community code must be 4-24 letters, numbers, _ or -.' }
  }
  return {
    ok: true,
    value: {
      location: { display_name: input.displayName.trim(), lat: latitude, lon: longitude },
      members: input.members.map((member) => ({ ...member, id: member.id.trim() })),
      routines: input.routines.map((routine, index) => ({
        ...routine,
        id: routine.id.trim() || `routine-${index + 1}`,
        member_id: routine.member_id.trim(),
      })),
      housing: input.housing,
      community_code: input.communityCode.trim() || null,
    },
  }
}

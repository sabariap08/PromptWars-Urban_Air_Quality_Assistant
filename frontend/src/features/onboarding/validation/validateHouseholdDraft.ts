import type { HouseholdInput } from '../../../types/api'

const TIME = /^([01]\d|2[0-3]):[0-5]\d$/

export type ValidationResult = { ok: true; value: HouseholdInput } | { ok: false; error: string }

type DraftInput = {
  displayName: string
  lat: string
  lon: string
  members: HouseholdInput['members']
  routines: HouseholdInput['routines']
  housing: HouseholdInput['housing']
  communityCode: string
}

function validateLocation(input: DraftInput): string | null {
  const lat = input.lat.trim()
  const lon = input.lon.trim()
  const latitude = Number(lat)
  const longitude = Number(lon)
  if (
    !input.displayName.trim() ||
    !lat ||
    !lon ||
    !Number.isFinite(latitude) ||
    !Number.isFinite(longitude)
  ) {
    return 'Enter a place name and valid coordinates.'
  }
  if (Math.abs(latitude) > 90 || Math.abs(longitude) > 180) {
    return 'Coordinates are outside valid ranges.'
  }
  return null
}

function validateMembers(members: HouseholdInput['members']): string | null {
  if (members.length < 1 || members.length > 4) {
    return 'Use between 1 and 4 household members.'
  }
  const ids = members.map((member) => member.id.trim())
  if (ids.some((id) => !id) || new Set(ids).size !== ids.length) {
    return 'Every member needs a unique short name.'
  }
  return null
}

function validateRoutines(routines: HouseholdInput['routines'], ids: string[]): string | null {
  if (routines.length > 12) return 'Use at most 12 routines.'
  for (const routine of routines) {
    if (!ids.includes(routine.member_id.trim())) {
      return `Routine ${routine.id} references an unknown member.`
    }
    if (
      ![routine.usual_start, routine.window_start, routine.window_end].every((time) =>
        TIME.test(time),
      )
    ) {
      return `Routine ${routine.id} times must use HH:MM.`
    }
  }
  return null
}

function normalize(input: DraftInput): HouseholdInput {
  return {
    location: {
      display_name: input.displayName.trim(),
      lat: Number(input.lat),
      lon: Number(input.lon),
    },
    members: input.members.map((member) => ({ ...member, id: member.id.trim() })),
    routines: input.routines.map((routine, index) => ({
      ...routine,
      id: routine.id.trim() || `routine-${index + 1}`,
      member_id: routine.member_id.trim(),
    })),
    housing: input.housing,
    community_code: input.communityCode.trim() || null,
  }
}

/**
 * Validates a household draft against frontend rules matching backend constraints.
 * @param input - Raw display name, coordinates, members, routines, housing and community code.
 * @returns A normalized HouseholdInput or a human-readable validation error.
 */
export function validateHouseholdDraft(input: DraftInput): ValidationResult {
  const locationError = validateLocation(input)
  if (locationError) return { ok: false, error: locationError }
  const memberError = validateMembers(input.members)
  if (memberError) return { ok: false, error: memberError }
  const ids = input.members.map((member) => member.id.trim())
  const routineError = validateRoutines(input.routines, ids)
  if (routineError) return { ok: false, error: routineError }
  if (input.communityCode && !/^[A-Za-z0-9_-]{4,24}$/.test(input.communityCode)) {
    return { ok: false, error: 'Community code must be 4-24 letters, numbers, _ or -.' }
  }
  return { ok: true, value: normalize(input) }
}

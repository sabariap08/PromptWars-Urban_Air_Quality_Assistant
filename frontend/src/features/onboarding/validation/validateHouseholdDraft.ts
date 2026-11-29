import type { HouseholdInput } from '../../../types/api'

const TIME = /^([01]\d|2[0-3]):[0-5]\d$/

export type OnboardingField = 'location' | 'members' | 'routines' | 'community' | 'form'
export type FieldError = { field: OnboardingField; code: string; message: string }
export type ValidationResult =
  { ok: true; value: HouseholdInput } | { ok: false; errors: FieldError[] }

type DraftInput = {
  displayName: string
  lat: string
  lon: string
  members: HouseholdInput['members']
  routines: HouseholdInput['routines']
  housing: HouseholdInput['housing']
  communityCode: string
}

function validationError(field: OnboardingField, code: string, message: string): FieldError {
  return { field, code, message }
}

function validateLocation(input: DraftInput): FieldError | null {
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
    return validationError(
      'location',
      'LOCATION_REQUIRED',
      'Enter a place name and valid coordinates.',
    )
  }
  if (Math.abs(latitude) > 90 || Math.abs(longitude) > 180) {
    return validationError('location', 'LOCATION_RANGE', 'Coordinates are outside valid ranges.')
  }
  return null
}

function validateMembers(members: HouseholdInput['members']): FieldError | null {
  if (members.length < 1 || members.length > 4) {
    return validationError('members', 'MEMBERS_COUNT', 'Use between 1 and 4 household members.')
  }
  const ids = members.map((member) => member.id.trim())
  if (ids.some((id) => !id) || new Set(ids).size !== ids.length) {
    return validationError('members', 'MEMBER_IDS', 'Every member needs a unique short name.')
  }
  return null
}

function validateRoutines(routines: HouseholdInput['routines'], ids: string[]): FieldError | null {
  if (routines.length > 12) {
    return validationError('routines', 'ROUTINES_COUNT', 'Use at most 12 routines.')
  }
  for (const routine of routines) {
    if (!ids.includes(routine.member_id.trim())) {
      return validationError(
        'routines',
        'ROUTINE_MEMBER',
        `Routine ${routine.id} references an unknown member.`,
      )
    }
    if (
      ![routine.usual_start, routine.window_start, routine.window_end].every((time) =>
        TIME.test(time),
      )
    ) {
      return validationError(
        'routines',
        'ROUTINE_TIME',
        `Routine ${routine.id} times must use HH:MM.`,
      )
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
 * @returns A normalized HouseholdInput or typed field errors.
 */
export function validateHouseholdDraft(input: DraftInput): ValidationResult {
  const errors = [
    validateLocation(input),
    validateMembers(input.members),
    validateRoutines(
      input.routines,
      input.members.map((member) => member.id.trim()),
    ),
    input.communityCode && !/^[A-Za-z0-9_-]{4,24}$/.test(input.communityCode)
      ? validationError(
          'community',
          'COMMUNITY_CODE',
          'Community code must be 4-24 letters, numbers, _ or -.',
        )
      : null,
  ].filter((error): error is FieldError => error !== null)
  if (errors.length) return { ok: false, errors }
  return { ok: true, value: normalize(input) }
}

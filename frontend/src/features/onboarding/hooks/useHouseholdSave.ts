import { useState } from 'react'
import { ApiError, createHousehold } from '../../../api/client'
import type { Household } from '../../../types/api'
import type { useHouseholdDraft } from '../hooks/useHouseholdDraft'
import type { FieldError } from '../validation/validateHouseholdDraft'
import { validateHouseholdDraft } from '../validation/validateHouseholdDraft'

type Draft = ReturnType<typeof useHouseholdDraft>

/**
 * Validates and submits a household draft.
 * @param draft - Controlled draft state from `useHouseholdDraft`.
 * @param onCreated - Callback receiving a successfully created household.
 * @returns Typed errors, busy state and a submit callback.
 */
export function useHouseholdSave(draft: Draft, onCreated: (h: Household) => void) {
  const [errors, setErrors] = useState<FieldError[]>([])
  const [busy, setBusy] = useState(false)

  async function submit() {
    const result = validateHouseholdDraft({
      displayName: draft.displayName,
      lat: draft.lat,
      lon: draft.lon,
      members: draft.members,
      routines: draft.routines,
      housing: draft.housing,
      communityCode: draft.communityCode,
    })
    if (!result.ok) {
      setErrors(result.errors)
      return
    }
    setBusy(true)
    setErrors([])
    try {
      onCreated(await createHousehold(result.value))
    } catch (caught) {
      const code = caught instanceof ApiError ? caught.code : 'SAVE_FAILED'
      const message = caught instanceof ApiError ? caught.message : 'Could not save the household.'
      setErrors([{ field: 'form', code, message }])
    } finally {
      setBusy(false)
    }
  }

  return { errors, setErrors, busy, submit }
}

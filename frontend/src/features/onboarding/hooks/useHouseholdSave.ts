import { useState } from 'react'
import { ApiError, createHousehold } from '../../../api/client'
import type { Household } from '../../../types/api'
import type { useHouseholdDraft } from '../hooks/useHouseholdDraft'
import { validateHouseholdDraft } from '../validation/validateHouseholdDraft'

type Draft = ReturnType<typeof useHouseholdDraft>

/**
 * Validates and submits a household draft.
 * @param draft - Controlled draft state from `useHouseholdDraft`.
 * @param onCreated - Callback receiving a successfully created household.
 * @returns Error text, busy state and a submit callback; failures become `error`.
 */
export function useHouseholdSave(draft: Draft, onCreated: (h: Household) => void) {
  const [error, setError] = useState('')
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
      setError(result.error)
      return
    }
    setBusy(true)
    setError('')
    try {
      onCreated(await createHousehold(result.value))
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'Could not save the household.')
    } finally {
      setBusy(false)
    }
  }

  return { error, setError, busy, submit }
}

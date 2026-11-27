import { useState } from 'react'
import { ApiError, createHousehold } from '../../api/client'
import type { Household } from '../../types/api'
import { HousingFields } from './components/HousingFields'
import { LocationField } from './components/LocationField'
import { MemberEditor } from './components/MemberEditor'
import { RoutineEditor } from './components/RoutineEditor'
import { useHouseholdDraft } from './hooks/useHouseholdDraft'
import { validateHouseholdDraft } from './validation/validateHouseholdDraft'

type Props = { existing: Household | null; onCreated: (household: Household) => void }

export function OnboardingForm({ existing, onCreated }: Props) {
  const draft = useHouseholdDraft(existing)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const errorId = 'onboarding-error'
  const locationInvalid = /place name|coordinates|valid ranges/i.test(error)
  const memberInvalid = /member/i.test(error)
  const routineInvalid = /Routine|routines/i.test(error)

  async function submit() {
    const result = validateHouseholdDraft({
      displayName: draft.displayName, lat: draft.lat, lon: draft.lon, members: draft.members,
      routines: draft.routines, housing: draft.housing, communityCode: draft.communityCode,
    })
    if (!result.ok) { setError(result.error); return }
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

  return (
    <div className="stack">
      <LocationField
        displayName={draft.displayName} lat={draft.lat} lon={draft.lon}
        onDisplayName={draft.setDisplayName} onLat={draft.setLat} onLon={draft.setLon}
        onError={setError} invalid={locationInvalid} errorId={errorId}
      />
      <MemberEditor members={draft.members} onChange={draft.setMembers} invalid={memberInvalid} errorId={errorId} />
      <RoutineEditor routines={draft.routines} members={draft.members} onChange={draft.setRoutines} invalid={routineInvalid} errorId={errorId} />
      <HousingFields housing={draft.housing} onChange={draft.setHousing} />
      <section className="card" aria-labelledby="community-heading">
        <h2 id="community-heading">Community</h2>
        <label htmlFor="community-code">
          Community code (optional)
          <input id="community-code" value={draft.communityCode} onChange={(e) => draft.setCommunityCode(e.target.value)} aria-invalid={/Community code/i.test(error)} aria-describedby={/Community code/i.test(error) ? errorId : undefined} />
        </label>
        <p className="muted">Pledges are stored as counts only. Nothing identifies your household.</p>
      </section>
      {error ? <p id={errorId} className="error" role="alert">{error}</p> : null}
      <button type="button" onClick={submit} disabled={busy}>{busy ? 'Saving...' : 'Save household and build plan'}</button>
    </div>
  )
}

import type { Household } from '../../types/api'
import { CommunityFields } from './components/CommunityFields'
import { FormActions } from './components/FormActions'
import { HousingFields } from './components/HousingFields'
import { LocationField } from './components/LocationField'
import { MemberEditor } from './components/MemberEditor'
import { RoutineEditor } from './components/RoutineEditor'
import { useHouseholdDraft } from './hooks/useHouseholdDraft'
import { useHouseholdSave } from './hooks/useHouseholdSave'

type Props = { existing: Household | null; onCreated: (household: Household) => void }
const ERROR_ID = 'onboarding-error'

/**
 * Collects and validates a household draft before creating it on the backend.
 * @param existing - Optional household used to prefill the draft.
 * @param onCreated - Callback receiving a successfully created household.
 * @returns The onboarding form; validation and API errors are shown in one alert.
 */
export function OnboardingForm({ existing, onCreated }: Props) {
  const draft = useHouseholdDraft(existing)
  const { error, setError, busy, submit } = useHouseholdSave(draft, onCreated)
  return (
    <div className="stack">
      <LocationField
        displayName={draft.displayName}
        lat={draft.lat}
        lon={draft.lon}
        onDisplayName={draft.setDisplayName}
        onLat={draft.setLat}
        onLon={draft.setLon}
        onError={setError}
        invalid={/place name|coordinates|valid ranges/i.test(error)}
        errorId={ERROR_ID}
      />
      <MemberEditor
        members={draft.members}
        onChange={draft.setMembers}
        invalid={/member/i.test(error)}
        errorId={ERROR_ID}
      />
      <RoutineEditor
        routines={draft.routines}
        members={draft.members}
        onChange={draft.setRoutines}
        invalid={/Routine|routines/i.test(error)}
        errorId={ERROR_ID}
      />
      <HousingFields housing={draft.housing} onChange={draft.setHousing} />
      <CommunityFields
        value={draft.communityCode}
        onChange={draft.setCommunityCode}
        invalid={/Community code/i.test(error)}
        errorId={ERROR_ID}
      />
      <FormActions error={error} busy={busy} onSubmit={submit} />
    </div>
  )
}

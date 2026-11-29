import type { Household } from '../../types/api'
import { CommunityFields } from './components/CommunityFields'
import { FormActions } from './components/FormActions'
import { HousingFields } from './components/HousingFields'
import { LocationField } from './components/LocationField'
import { MemberEditor } from './components/MemberEditor'
import { RoutineEditor } from './components/RoutineEditor'
import { useHouseholdDraft } from './hooks/useHouseholdDraft'
import { useHouseholdSave } from './hooks/useHouseholdSave'
import type { FieldError } from './validation/validateHouseholdDraft'

type Props = { existing: Household | null; onCreated: (household: Household) => void }
const ERROR_ID = 'onboarding-error'

/** Collects and validates a household draft before creating it on the backend. */
export function OnboardingForm({ existing, onCreated }: Props) {
  const draft = useHouseholdDraft(existing)
  const { errors, setErrors, busy, submit } = useHouseholdSave(draft, onCreated)
  const hasError = (field: FieldError['field']) => errors.some((error) => error.field === field)

  return (
    <div className="stack">
      <LocationField
        displayName={draft.displayName}
        lat={draft.lat}
        lon={draft.lon}
        onDisplayName={draft.setDisplayName}
        onLat={draft.setLat}
        onLon={draft.setLon}
        onError={(message) =>
          setErrors([{ field: 'location', code: 'PLACE_SEARCH_FAILED', message }])
        }
        invalid={hasError('location')}
        errorId={ERROR_ID}
      />
      <MemberEditor
        members={draft.members}
        onChange={draft.setMembers}
        invalid={hasError('members')}
        errorId={ERROR_ID}
      />
      <RoutineEditor
        routines={draft.routines}
        members={draft.members}
        onChange={draft.setRoutines}
        invalid={hasError('routines')}
        errorId={ERROR_ID}
      />
      <HousingFields housing={draft.housing} onChange={draft.setHousing} />
      <CommunityFields
        value={draft.communityCode}
        onChange={draft.setCommunityCode}
        invalid={hasError('community')}
        errorId={ERROR_ID}
      />
      <FormActions errors={errors} busy={busy} onSubmit={submit} />
    </div>
  )
}

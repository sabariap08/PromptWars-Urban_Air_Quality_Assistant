import type { MemberInput, RoutineInput } from '../../../types/api'
import { RoutineDetails } from './routineFields/RoutineDetails'
import { RoutineTiming } from './routineFields/RoutineTiming'

type Props = {
  routine: RoutineInput
  index: number
  members: MemberInput[]
  invalid: boolean
  errorId: string
  onUpdate: (patch: Partial<RoutineInput>) => void
}

/**
 * Renders one complete routine fieldset.
 * @param routine - Current routine values.
 * @param index - Row index used for stable input ids and labels.
 * @param members - Members available for assignment.
 * @param invalid - Whether the shared error applies to these fields.
 * @param errorId - Id of the shared error element.
 * @param onUpdate - Callback receiving a partial routine patch.
 * @returns A labelled routine fieldset; no failure modes.
 */
export function RoutineFields({ routine, index, members, invalid, errorId, onUpdate }: Props) {
  return (
    <fieldset className="routine">
      <legend>Routine {index + 1}</legend>
      <RoutineDetails
        routine={routine}
        index={index}
        members={members}
        invalid={invalid}
        errorId={errorId}
        onUpdate={onUpdate}
      />
      <RoutineTiming
        routine={routine}
        index={index}
        invalid={invalid}
        errorId={errorId}
        onUpdate={onUpdate}
      />
    </fieldset>
  )
}

import type { MemberInput, RoutineInput } from '../../../types/api'
import { RoutineFields } from './RoutineFields'

type Props = {
  routines: RoutineInput[]
  members: MemberInput[]
  onChange: (routines: RoutineInput[]) => void
  invalid: boolean
  errorId: string
}

/**
 * Edits daily routines and their member, timing and travel assumptions.
 * @param routines - Current routine list.
 * @param members - Members available for assignment.
 * @param onChange - Callback receiving the updated list.
 * @param invalid - Whether the shared error applies to routine fields.
 * @param errorId - Id of the shared error element.
 * @returns A routine editor section; no failure modes.
 */
export function RoutineEditor({ routines, members, onChange, invalid, errorId }: Props) {
  function update(index: number, patch: Partial<RoutineInput>) {
    onChange(routines.map((item, i) => (i === index ? { ...item, ...patch } : item)))
  }
  function add() {
    onChange([
      ...routines,
      {
        id: `routine-${routines.length + 1}`,
        member_id: members[0]?.id ?? '',
        activity: 'errands',
        duration_min: 30,
        usual_start: '12:00',
        window_start: '08:00',
        window_end: '18:00',
        mode: 'walk',
        distance_km: 1,
        flexible: true,
      },
    ])
  }
  return (
    <section className="card" aria-labelledby="routines-heading">
      <div className="row row--between">
        <h2 id="routines-heading">Daily routines</h2>
        <button type="button" onClick={add} disabled={routines.length >= 12}>
          Add routine
        </button>
      </div>
      {routines.map((routine, index) => (
        <RoutineFields
          key={routine.id || index}
          routine={routine}
          index={index}
          members={members}
          invalid={invalid}
          errorId={errorId}
          onUpdate={(patch) => update(index, patch)}
        />
      ))}
    </section>
  )
}

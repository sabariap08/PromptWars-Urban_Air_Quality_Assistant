import type { Activity, MemberInput, Mode, RoutineInput } from '../../../../types/api'
import { ACTIVITIES, MODES } from '../../constants/routines'

type Option = { value: string; label: string }
type Props = {
  routine: RoutineInput
  index: number
  members: MemberInput[]
  invalid: boolean
  errorId: string
  onUpdate: (patch: Partial<RoutineInput>) => void
}

function RoutineSelect({
  id,
  label,
  value,
  options,
  invalid,
  errorId,
  onChange,
}: {
  id: string
  label: string
  value: string
  options: Option[]
  invalid: boolean
  errorId: string
  onChange: (value: string) => void
}) {
  return (
    <label htmlFor={id}>
      {label}
      <select
        id={id}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        aria-invalid={invalid}
        aria-describedby={invalid ? errorId : undefined}
      >
        {options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
    </label>
  )
}

/**
 * Renders routine member, activity, mode and duration fields.
 * @param routine - Current routine values.
 * @param index - Row index used for stable input ids.
 * @param members - Members available for assignment.
 * @param invalid - Whether the shared error applies to these fields.
 * @param errorId - Id of the shared error element.
 * @param onUpdate - Callback receiving a partial routine patch.
 * @returns Four labelled fields; no failure modes.
 */
export function RoutineDetails({ routine, index, members, invalid, errorId, onUpdate }: Props) {
  const validation = { invalid, errorId }
  return (
    <div className="grid grid--4">
      <RoutineSelect
        id={`routine-member-${index}`}
        label="Member"
        value={routine.member_id}
        options={members.map((member) => ({ value: member.id, label: member.id }))}
        {...validation}
        onChange={(value) => onUpdate({ member_id: value })}
      />
      <RoutineSelect
        id={`routine-activity-${index}`}
        label="Activity"
        value={routine.activity}
        options={ACTIVITIES.map((activity) => ({
          value: activity,
          label: activity.replaceAll('_', ' '),
        }))}
        {...validation}
        onChange={(value) => onUpdate({ activity: value as Activity })}
      />
      <RoutineSelect
        id={`routine-mode-${index}`}
        label="Mode"
        value={routine.mode}
        options={MODES.map((mode) => ({ value: mode, label: mode.replaceAll('_', ' ') }))}
        {...validation}
        onChange={(value) => onUpdate({ mode: value as Mode })}
      />
      <label htmlFor={`routine-duration-${index}`}>
        Minutes
        <input
          id={`routine-duration-${index}`}
          type="number"
          min={5}
          max={240}
          value={routine.duration_min}
          onChange={(event) => onUpdate({ duration_min: Number(event.target.value) })}
        />
      </label>
    </div>
  )
}

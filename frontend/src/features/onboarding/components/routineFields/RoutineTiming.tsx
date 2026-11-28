import type { RoutineInput } from '../../../../types/api'

type Props = {
  routine: RoutineInput
  index: number
  invalid: boolean
  errorId: string
  onUpdate: (patch: Partial<RoutineInput>) => void
}

function FlexibleControl({
  index,
  flexible,
  onUpdate,
}: Omit<Props, 'routine' | 'invalid' | 'errorId'> & { flexible: boolean }) {
  return (
    <label className="checkbox" htmlFor={`routine-flexible-${index}`}>
      <input
        id={`routine-flexible-${index}`}
        type="checkbox"
        checked={flexible}
        onChange={(event) => onUpdate({ flexible: event.target.checked })}
      />
      Flexible by about 30 minutes
    </label>
  )
}

/**
 * Renders routine timing, window and distance fields.
 * @param routine - Current routine values.
 * @param index - Row index used for stable input ids.
 * @param invalid - Whether the shared error applies to these fields.
 * @param errorId - Id of the shared error element.
 * @param onUpdate - Callback receiving a partial routine patch.
 * @returns Labelled timing fields; no failure modes.
 */
export function RoutineTiming({ routine, index, invalid, errorId, onUpdate }: Props) {
  const validation = { 'aria-invalid': invalid, 'aria-describedby': invalid ? errorId : undefined }
  return (
    <>
      <div className="grid grid--4">
        <label htmlFor={`routine-usual-${index}`}>
          Usual start
          <input
            id={`routine-usual-${index}`}
            value={routine.usual_start}
            onChange={(event) => onUpdate({ usual_start: event.target.value })}
            {...validation}
          />
        </label>
        <label htmlFor={`routine-window-start-${index}`}>
          Window start
          <input
            id={`routine-window-start-${index}`}
            value={routine.window_start}
            onChange={(event) => onUpdate({ window_start: event.target.value })}
            {...validation}
          />
        </label>
        <label htmlFor={`routine-window-end-${index}`}>
          Window end
          <input
            id={`routine-window-end-${index}`}
            value={routine.window_end}
            onChange={(event) => onUpdate({ window_end: event.target.value })}
            {...validation}
          />
        </label>
        <label htmlFor={`routine-distance-${index}`}>
          Distance (km)
          <input
            id={`routine-distance-${index}`}
            type="number"
            min={0}
            max={200}
            step={0.1}
            value={routine.distance_km}
            onChange={(event) => onUpdate({ distance_km: Number(event.target.value) })}
          />
        </label>
      </div>
      <FlexibleControl index={index} flexible={routine.flexible} onUpdate={onUpdate} />
    </>
  )
}

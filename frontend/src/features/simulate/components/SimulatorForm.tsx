import type { Mode, RoutineInput } from '../../../types/api'
import { titleCase } from '../../../utils/format'

const MODES: Mode[] = [
  'walk',
  'cycle',
  'two_wheeler',
  'car',
  'auto_rickshaw',
  'bus',
  'metro',
  'indoor',
]

function ModeSelect({
  label,
  value,
  onChange,
}: {
  label: string
  value: Mode
  onChange: (value: Mode) => void
}) {
  return (
    <label>
      {label}
      <select value={value} onChange={(event) => onChange(event.target.value as Mode)}>
        {MODES.map((mode) => (
          <option key={mode} value={mode}>
            {mode}
          </option>
        ))}
      </select>
    </label>
  )
}

type Props = {
  routines: RoutineInput[]
  routineId: string
  onRoutineId: (value: string) => void
  optionA: Mode
  onOptionA: (value: Mode) => void
  optionB: Mode
  onOptionB: (value: Mode) => void
  distance: string
  onDistance: (value: string) => void
  error: string
  busy: boolean
  onRun: () => void
}

/**
 * Collects the routine and two travel modes for a simulation.
 * @param props - Controlled form values and callbacks.
 * @returns A form card with inline validation errors.
 */
export function SimulatorForm({
  routines,
  routineId,
  onRoutineId,
  optionA,
  onOptionA,
  optionB,
  onOptionB,
  distance,
  onDistance,
  error,
  busy,
  onRun,
}: Props) {
  return (
    <section className="card">
      <h2>Compare two choices</h2>
      <p className="muted">
        The backend recomputes every range. The UI never calculates exposure itself.
      </p>
      <div className="grid grid--4">
        <label>
          Routine
          <select value={routineId} onChange={(event) => onRoutineId(event.target.value)}>
            {routines.map((routine) => (
              <option key={routine.id} value={routine.id}>
                {titleCase(routine.activity)} at {routine.usual_start}
              </option>
            ))}
          </select>
        </label>
        <ModeSelect label="Option A" value={optionA} onChange={onOptionA} />
        <ModeSelect label="Option B" value={optionB} onChange={onOptionB} />
        <label>
          Distance (km)
          <input
            value={distance}
            inputMode="decimal"
            onChange={(event) => onDistance(event.target.value)}
          />
        </label>
      </div>
      {error ? <p className="error">{error}</p> : null}
      <button type="button" onClick={onRun} disabled={busy}>
        {busy ? 'Comparing...' : 'Compare options'}
      </button>
    </section>
  )
}

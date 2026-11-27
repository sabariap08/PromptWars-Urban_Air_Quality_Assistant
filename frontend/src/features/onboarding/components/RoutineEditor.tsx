import type { Activity, MemberInput, Mode, RoutineInput } from '../../../types/api'

const ACTIVITIES: Activity[] = ['outdoor_play', 'school_commute', 'work_commute', 'exercise', 'errands', 'gardening']
const MODES: Mode[] = ['walk', 'cycle', 'two_wheeler', 'car', 'auto_rickshaw', 'bus', 'metro', 'indoor']

type Props = { routines: RoutineInput[]; members: MemberInput[]; onChange: (r: RoutineInput[]) => void; invalid: boolean; errorId: string }

export function RoutineEditor({ routines, members, onChange, invalid, errorId }: Props) {
  function update(index: number, patch: Partial<RoutineInput>) {
    onChange(routines.map((item, i) => (i === index ? { ...item, ...patch } : item)))
  }
  function add() {
    onChange([...routines, { id: `routine-${routines.length + 1}`, member_id: members[0]?.id ?? '', activity: 'errands', duration_min: 30, usual_start: '12:00', window_start: '08:00', window_end: '18:00', mode: 'walk', distance_km: 1, flexible: true }])
  }
  return (
    <section className="card" aria-labelledby="routines-heading">
      <div className="row row--between">
        <h2 id="routines-heading">Daily routines</h2>
        <button type="button" onClick={add} disabled={routines.length >= 12}>Add routine</button>
      </div>
      {routines.map((routine, index) => (
        <fieldset className="routine" key={routine.id || index}>
          <legend>Routine {index + 1}</legend>
          <div className="grid grid--4">
            <label htmlFor={`routine-member-${index}`}>Member
              <select id={`routine-member-${index}`} value={routine.member_id} onChange={(e) => update(index, { member_id: e.target.value })} aria-invalid={invalid} aria-describedby={invalid ? errorId : undefined}>
                {members.map((m) => <option key={m.id} value={m.id}>{m.id}</option>)}
              </select>
            </label>
            <label htmlFor={`routine-activity-${index}`}>Activity
              <select id={`routine-activity-${index}`} value={routine.activity} onChange={(e) => update(index, { activity: e.target.value as Activity })}>
                {ACTIVITIES.map((a) => <option key={a} value={a}>{a.replaceAll('_', ' ')}</option>)}
              </select>
            </label>
            <label htmlFor={`routine-mode-${index}`}>Mode
              <select id={`routine-mode-${index}`} value={routine.mode} onChange={(e) => update(index, { mode: e.target.value as Mode })}>
                {MODES.map((m) => <option key={m} value={m}>{m.replaceAll('_', ' ')}</option>)}
              </select>
            </label>
            <label htmlFor={`routine-duration-${index}`}>Minutes
              <input id={`routine-duration-${index}`} type="number" min={5} max={240} value={routine.duration_min} onChange={(e) => update(index, { duration_min: Number(e.target.value) })} />
            </label>
          </div>
          <div className="grid grid--4">
            <label htmlFor={`routine-usual-${index}`}>Usual start
              <input id={`routine-usual-${index}`} value={routine.usual_start} onChange={(e) => update(index, { usual_start: e.target.value })} aria-invalid={invalid} aria-describedby={invalid ? errorId : undefined} />
            </label>
            <label htmlFor={`routine-window-start-${index}`}>Window start
              <input id={`routine-window-start-${index}`} value={routine.window_start} onChange={(e) => update(index, { window_start: e.target.value })} aria-invalid={invalid} aria-describedby={invalid ? errorId : undefined} />
            </label>
            <label htmlFor={`routine-window-end-${index}`}>Window end
              <input id={`routine-window-end-${index}`} value={routine.window_end} onChange={(e) => update(index, { window_end: e.target.value })} aria-invalid={invalid} aria-describedby={invalid ? errorId : undefined} />
            </label>
            <label htmlFor={`routine-distance-${index}`}>Distance (km)
              <input id={`routine-distance-${index}`} type="number" min={0} max={200} step={0.1} value={routine.distance_km} onChange={(e) => update(index, { distance_km: Number(e.target.value) })} />
            </label>
          </div>
          <label className="checkbox" htmlFor={`routine-flexible-${index}`}>
            <input id={`routine-flexible-${index}`} type="checkbox" checked={routine.flexible} onChange={(e) => update(index, { flexible: e.target.checked })} />
            Flexible by about 30 minutes
          </label>
        </fieldset>
      ))}
    </section>
  )
}

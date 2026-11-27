import { useState } from 'react'
import { ApiError, simulate } from '../../api/client'
import type { Mode, RoutineInput, Simulation } from '../../types/api'
import { formatRange, titleCase } from '../../utils/format'

const MODES: Mode[] = ['walk', 'cycle', 'two_wheeler', 'car', 'auto_rickshaw', 'bus', 'metro', 'indoor']

type Props = {
  householdId: string
  token: string
  routines: RoutineInput[]
}

export function SimulatorView({ householdId, token, routines }: Props) {
  const [routineId, setRoutineId] = useState(routines[0]?.id ?? '')
  const [optionA, setOptionA] = useState<Mode>('car')
  const [optionB, setOptionB] = useState<Mode>('metro')
  const [distance, setDistance] = useState('5')
  const [result, setResult] = useState<Simulation | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function run() {
    if (!routineId || optionA === optionB) {
      setError('Choose a routine and two different modes.')
      return
    }
    setBusy(true)
    setError('')
    try {
      setResult(
        await simulate(householdId, token, {
          routine_id: routineId,
          option_a: optionA,
          option_b: optionB,
          distance_km: Number(distance),
        }),
      )
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'Simulation failed.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="stack">
      <section className="card">
        <h2>Compare two choices</h2>
        <p className="muted">The backend recomputes every range. The UI never calculates exposure itself.</p>
        <div className="grid grid--4">
          <label>
            Routine
            <select value={routineId} onChange={(event) => setRoutineId(event.target.value)}>
              {routines.map((routine) => (
                <option key={routine.id} value={routine.id}>
                  {titleCase(routine.activity)} at {routine.usual_start}
                </option>
              ))}
            </select>
          </label>
          <label>
            Option A
            <select value={optionA} onChange={(event) => setOptionA(event.target.value as Mode)}>
              {MODES.map((mode) => (
                <option key={mode} value={mode}>
                  {mode}
                </option>
              ))}
            </select>
          </label>
          <label>
            Option B
            <select value={optionB} onChange={(event) => setOptionB(event.target.value as Mode)}>
              {MODES.map((mode) => (
                <option key={mode} value={mode}>
                  {mode}
                </option>
              ))}
            </select>
          </label>
          <label>
            Distance (km)
            <input value={distance} inputMode="decimal" onChange={(event) => setDistance(event.target.value)} />
          </label>
        </div>
        {error ? <p className="error">{error}</p> : null}
        <button type="button" onClick={run} disabled={busy}>
          {busy ? 'Comparing...' : 'Compare options'}
        </button>
      </section>

      {result ? (
        <section className="card">
          <h2>Comparison</h2>
          <div className="stack">
            {result.modes.map((mode) => (
              <article className="recommendation" key={mode.mode}>
                <h3>
                  {mode.rank}. {titleCase(mode.mode)}
                </h3>
                <p>{mode.note}</p>
                <dl className="facts">
                  <div>
                    <dt>Time</dt>
                    <dd>{mode.time_min} min</dd>
                  </div>
                  <div>
                    <dt>Exposure index</dt>
                    <dd>{formatRange(mode.exposure)}</dd>
                  </div>
                  <div>
                    <dt>CO2e</dt>
                    <dd>{formatRange(mode.co2e_g, ' g')}</dd>
                  </div>
                </dl>
              </article>
            ))}
          </div>
          <ul>
            {[...result.assumptions, ...result.limitations].map((note, index) => (
              <li key={index}>{note}</li>
            ))}
          </ul>
        </section>
      ) : null}
    </div>
  )
}

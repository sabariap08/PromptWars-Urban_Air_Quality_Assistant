import { useState } from 'react'
import type { Mode, RoutineInput } from '../../types/api'
import { ComparisonResult } from './components/ComparisonResult'
import { SimulatorForm } from './components/SimulatorForm'
import { useSimulationRun } from './hooks/useSimulationRun'

type Props = {
  householdId: string
  token: string
  routines: RoutineInput[]
}

/**
 * Lets users compare two travel modes through the backend simulator.
 * @param householdId - Household identifier for simulation calls.
 * @param token - Access token for private calls.
 * @param routines - Routines selectable for comparison.
 * @returns A form and optional comparison card; validation and API errors appear inline.
 */
export function SimulatorView({ householdId, token, routines }: Props) {
  const [routineId, setRoutineId] = useState(routines[0]?.id ?? '')
  const [optionA, setOptionA] = useState<Mode>('car')
  const [optionB, setOptionB] = useState<Mode>('metro')
  const [distance, setDistance] = useState('5')
  const { result, error, setError, busy, run } = useSimulationRun(householdId, token)
  async function submit() {
    if (!routineId || optionA === optionB) {
      setError('Choose a routine and two different modes.')
      return
    }
    await run({
      routine_id: routineId,
      option_a: optionA,
      option_b: optionB,
      distance_km: Number(distance),
    })
  }
  return (
    <div className="stack">
      <SimulatorForm
        routines={routines}
        routineId={routineId}
        onRoutineId={setRoutineId}
        optionA={optionA}
        onOptionA={setOptionA}
        optionB={optionB}
        onOptionB={setOptionB}
        distance={distance}
        onDistance={setDistance}
        error={error}
        busy={busy}
        onRun={submit}
      />
      {result ? <ComparisonResult result={result} /> : null}
    </div>
  )
}

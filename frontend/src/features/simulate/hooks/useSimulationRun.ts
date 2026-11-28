import { useState } from 'react'
import { ApiError, simulate } from '../../../api/client'
import type { Mode, Simulation } from '../../../types/api'

export type SimulationRequest = {
  routine_id: string
  option_a: Mode
  option_b: Mode
  distance_km: number
}

/**
 * Manages simulator requests and their result state.
 * @param householdId - Household identifier for simulation calls.
 * @param token - Access token for private calls.
 * @returns Result, busy/error state and a submit callback; API failures become `error`.
 */
export function useSimulationRun(householdId: string, token: string) {
  const [result, setResult] = useState<Simulation | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function run(request: SimulationRequest) {
    setBusy(true)
    setError('')
    try {
      setResult(await simulate(householdId, token, request))
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'Simulation failed.')
    } finally {
      setBusy(false)
    }
  }

  return { result, error, setError, busy, run }
}

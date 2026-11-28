import { ApiError } from '../api/client'
import { loadPlanBundle } from '../features/plan/loadPlanBundle'
import type { Forecast, Household, Plan } from '../types/api'
import { useCallback, useRef, useState } from 'react'

/**
 * Owns the loaded household, forecast and plan snapshot for the active session.
 * @returns State setters plus `loadFor`, `clearData`, and the dedupe key ref.
 * Failures are reported through `error`; partial data is cleared.
 */
export function usePlanData() {
  const [household, setHousehold] = useState<Household | null>(null)
  const [forecast, setForecast] = useState<Forecast | null>(null)
  const [plan, setPlan] = useState<Plan | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const loadedKey = useRef<string | null>(null)

  const loadFor = useCallback(async (id: string, token: string) => {
    setLoading(true)
    setError('')
    try {
      const loaded = await loadPlanBundle(id, token)
      setHousehold(loaded.household)
      setForecast(loaded.forecast)
      setPlan(loaded.plan)
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'Could not load this household.')
      setHousehold(null)
      setPlan(null)
      setForecast(null)
    } finally {
      setLoading(false)
    }
  }, [])

  const clearData = useCallback(() => {
    setHousehold(null)
    setForecast(null)
    setPlan(null)
  }, [])

  return {
    household,
    forecast,
    plan,
    error,
    setError,
    loading,
    loadedKey,
    loadFor,
    clearData,
  }
}

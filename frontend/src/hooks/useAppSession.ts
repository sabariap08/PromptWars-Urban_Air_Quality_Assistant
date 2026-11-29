import { useCallback, useEffect, useRef, useState } from 'react'
import type { Tab } from '../types/navigation'
import { useAppHandlers } from './useAppHandlers'
import { usePlanData } from './usePlanData'
import { useSession } from './useSession'
import { useStatus } from './useStatus'

/**
 * Coordinates session persistence, plan loading, tab selection and assistant handoff.
 * @returns Session state, loaded data, loading/error flags, and handlers for onboarding, reset and "why" actions.
 * Failed loads are reported via `error`; failed session writes leave the in-memory session unchanged.
 */
export function useAppSession() {
  const focusRequest = useRef(false)
  const requestFocus = useCallback(() => {
    focusRequest.current = true
  }, [])
  const { session, save, clear } = useSession()
  const { household, forecast, plan, error, setError, loading, loadedKey, loadFor, clearData } =
    usePlanData()
  const status = useStatus()
  const [tab, setTab] = useState<Tab>('plan')
  const [question, setQuestion] = useState('')
  const { handleCreated, handleReset, handleWhy } = useAppHandlers({
    save,
    clear,
    clearData,
    setError,
    setQuestion,
    setTab,
    loadedKey,
    requestFocus,
  })
  useEffect(() => {
    if (!session) {
      loadedKey.current = null
      return
    }
    const key = `${session.id}:${session.token}`
    if (loadedKey.current === key) return
    loadedKey.current = key
    void loadFor(session.id, session.token)
  }, [session, loadedKey, loadFor])

  return {
    session,
    household,
    forecast,
    plan,
    status,
    tab,
    setTab,
    question,
    setQuestion,
    error,
    loading,
    handleCreated,
    handleReset,
    handleWhy,
    focusRequest,
  }
}

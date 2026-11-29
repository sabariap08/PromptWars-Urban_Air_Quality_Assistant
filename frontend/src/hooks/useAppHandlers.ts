import { useCallback, type MutableRefObject } from 'react'
import type { Household, Recommendation } from '../types/api'
import type { Tab } from '../types/navigation'
import type { SavedSession } from './useSession'

type Params = {
  save: (session: SavedSession) => void
  clear: () => void
  clearData: () => void
  setError: (message: string) => void
  setQuestion: (question: string) => void
  setTab: (tab: Tab) => void
  loadedKey: MutableRefObject<string | null>
  requestFocus: () => void
}

/**
 * Builds stable session and assistant handlers for the app shell.
 * @param params - Session mutators, view setters, error setter, load dedupe ref and focus request.
 * @returns `handleCreated`, `handleReset` and `handleWhy` callbacks.
 * Missing tokens are reported through `setError` instead of saving a partial session.
 */
export function useAppHandlers({
  save,
  clear,
  clearData,
  setError,
  setQuestion,
  setTab,
  loadedKey,
  requestFocus,
}: Params) {
  const handleCreated = useCallback(
    (created: Household) => {
      if (!created.token) {
        setError('The service did not return an access token. Please try again.')
        return
      }
      save({ id: created.id, token: created.token })
      loadedKey.current = null
      requestFocus()
    },
    [save, setError, loadedKey, requestFocus],
  )

  const handleReset = useCallback(() => {
    clear()
    clearData()
    setTab('plan')
    setQuestion('')
    loadedKey.current = null
    requestFocus()
  }, [clear, clearData, setTab, setQuestion, loadedKey, requestFocus])

  const handleWhy = useCallback(
    (item: Recommendation) => {
      setQuestion(`Why this recommendation? ${item.action}`)
      setTab('assistant')
      requestFocus()
    },
    [setQuestion, setTab, requestFocus],
  )

  return { handleCreated, handleReset, handleWhy }
}

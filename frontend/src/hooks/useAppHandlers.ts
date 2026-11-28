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
}

/**
 * Builds stable session and assistant handlers for the app shell.
 * @param params - Session mutators, view setters, error setter and load dedupe ref.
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
}: Params) {
  const handleCreated = useCallback(
    (created: Household) => {
      if (!created.token) {
        setError('The service did not return an access token. Please try again.')
        return
      }
      save({ id: created.id, token: created.token })
      loadedKey.current = null
    },
    [save, setError, loadedKey],
  )

  const handleReset = useCallback(() => {
    clear()
    clearData()
    setTab('plan')
    setQuestion('')
    loadedKey.current = null
  }, [clear, clearData, setTab, setQuestion, loadedKey])

  const handleWhy = useCallback(
    (item: Recommendation) => {
      setQuestion(`Why this recommendation? ${item.action}`)
      setTab('assistant')
    },
    [setQuestion, setTab],
  )

  return { handleCreated, handleReset, handleWhy }
}

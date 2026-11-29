import { useCallback, useState } from 'react'

export type SavedSession = { id: string; token: string }

let activeSession: SavedSession | null = null

/** Sets the in-memory session used by mounted hooks and same-page session restores. */
export function setActiveSession(next: SavedSession | null): void {
  activeSession = next
}

/**
 * Reads and updates the household session held only in memory.
 * @returns Current session plus `save` and `clear` handlers.
 */
export function useSession() {
  const [session, setSession] = useState<SavedSession | null>(() => activeSession)

  const save = useCallback((next: SavedSession) => {
    activeSession = next
    setSession(next)
  }, [])

  const clear = useCallback(() => {
    activeSession = null
    setSession(null)
  }, [])

  return { session, save, clear }
}

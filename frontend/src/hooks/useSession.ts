import { useCallback, useState } from 'react'

const HOUSEHOLD_KEY = 'uaa.household'
const TOKEN_KEY = 'uaa.token'

export type SavedSession = { id: string; token: string }

function read(): SavedSession | null {
  try {
    const id = window.sessionStorage.getItem(HOUSEHOLD_KEY)
    const token = window.sessionStorage.getItem(TOKEN_KEY)
    return id && token ? { id, token } : null
  } catch {
    return null
  }
}

export function useSession() {
  const [session, setSession] = useState<SavedSession | null>(() => read())

  const save = useCallback((next: SavedSession) => {
    try {
      window.sessionStorage.setItem(HOUSEHOLD_KEY, next.id)
      window.sessionStorage.setItem(TOKEN_KEY, next.token)
    } catch {
      return
    }
    setSession(next)
  }, [])

  const clear = useCallback(() => {
    try {
      window.sessionStorage.removeItem(HOUSEHOLD_KEY)
      window.sessionStorage.removeItem(TOKEN_KEY)
    } catch {
      return
    }
    setSession(null)
  }, [])

  return { session, save, clear }
}

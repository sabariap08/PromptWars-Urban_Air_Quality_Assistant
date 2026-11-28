import { useState } from 'react'
import { ApiError, searchLocations } from '../../../api/client'
import type { LocationResult } from '../../../types/api'

/**
 * Manages place-search state and backend calls.
 * @param onError - Callback reporting search failures.
 * @returns Query, results, busy state and search/clear callbacks; failures are passed to `onError`.
 */
export function useLocationSearch(onError: (message: string) => void) {
  const [query, setQuery] = useState('')
  const [results, setResults] = useState<LocationResult[]>([])
  const [searching, setSearching] = useState(false)

  async function findPlace() {
    if (query.trim().length < 2) return
    setSearching(true)
    onError('')
    try {
      setResults(await searchLocations(query.trim()))
    } catch (caught) {
      onError(caught instanceof ApiError ? caught.message : 'Location search failed.')
    } finally {
      setSearching(false)
    }
  }

  function clearResults() {
    setResults([])
  }

  return { query, setQuery, results, searching, findPlace, clearResults }
}

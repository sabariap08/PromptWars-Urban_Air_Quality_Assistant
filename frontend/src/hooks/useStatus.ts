import { useEffect, useState } from 'react'
import { getStatus } from '../api/client'
import type { Status } from '../types/api'

/**
 * Loads backend capability status once for the lifetime of the component.
 * @returns Status payload, or null when the request fails.
 */
export function useStatus(): Status | null {
  const [status, setStatus] = useState<Status | null>(null)
  useEffect(() => {
    getStatus()
      .then(setStatus)
      .catch(() => setStatus(null))
  }, [])
  return status
}

import { useCallback, useEffect, useRef, useState } from 'react'
import { ApiError, communitySummary, pledge } from '../../../api/client'
import type { CommunitySummary } from '../../../types/api'

const CODE_PATTERN = /^[A-Za-z0-9_-]{4,24}$/

const ACTIONS = [
  'IN-VENT-001',
  'IN-COOK-001',
  'IN-SWEEP-001',
  'IN-FILT-001',
  'MODE-CYCLE',
  'MODE-TRANSIT',
]

/**
 * Manages community code, pledge submission and the privacy-thresholded summary.
 * @param householdId - Household identifier for pledge calls.
 * @param token - Access token for private calls.
 * @param householdCode - Initial community code.
 * @param active - Whether the containing tab panel is visible.
 * @returns Controlled form values, status text and a submit callback; API failures become `error`.
 */
export function useCommunityPledge(
  householdId: string,
  token: string,
  householdCode: string | null,
  active = true,
) {
  const [code, setCode] = useState(householdCode ?? '')
  const [action, setAction] = useState(ACTIONS[0])
  const [summary, setSummary] = useState<CommunitySummary | null>(null)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const loadedCode = useRef('')
  const load = useCallback(async () => {
    if (!CODE_PATTERN.test(code)) return
    try {
      const loaded = await communitySummary(code)
      setSummary(loaded)
      loadedCode.current = code
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'Community summary failed.')
    }
  }, [code])

  useEffect(() => {
    if (!active || !CODE_PATTERN.test(code) || loadedCode.current === code) return
    void load()
  }, [active, code, load])
  async function submit() {
    setBusy(true)
    setError('')
    setMessage('')
    try {
      const result = await pledge(householdId, token, { community_code: code, action_id: action })
      setSummary(result.summary)
      setMessage(
        result.recorded
          ? 'Pledge recorded as one anonymous count.'
          : 'Already recorded for this week.',
      )
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'Could not record the pledge.')
    } finally {
      setBusy(false)
    }
  }

  return { code, setCode, action, setAction, summary, message, error, busy, submit }
}

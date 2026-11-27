import { useCallback, useEffect, useState } from 'react'
import { ApiError, communitySummary, pledge } from '../../api/client'
import type { CommunitySummary } from '../../types/api'

const ACTIONS = [
  'IN-VENT-001',
  'IN-COOK-001',
  'IN-SWEEP-001',
  'IN-FILT-001',
  'MODE-CYCLE',
  'MODE-TRANSIT',
]

type Props = {
  householdId: string
  token: string
  householdCode: string | null
}

export function CommunityView({ householdId, token, householdCode }: Props) {
  const [code, setCode] = useState(householdCode ?? '')
  const [action, setAction] = useState(ACTIONS[0])
  const [summary, setSummary] = useState<CommunitySummary | null>(null)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const load = useCallback(async () => {
    if (!/^[A-Za-z0-9_-]{4,24}$/.test(code)) return
    try {
      setSummary(await communitySummary(code))
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'Community summary failed.')
    }
  }, [code])

  useEffect(() => {
    void load()
  }, [load])

  async function submit() {
    setBusy(true)
    setError('')
    setMessage('')
    try {
      const result = await pledge(householdId, token, { community_code: code, action_id: action })
      setSummary(result.summary)
      setMessage(result.recorded ? 'Pledge recorded as one anonymous count.' : 'Already recorded for this week.')
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'Could not record the pledge.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="stack">
      <section className="card">
        <h2>Community pledge</h2>
        <p className="muted">
          Only weekly action counts are published. Counts below the privacy threshold are hidden.
        </p>
        <div className="grid grid--2">
          <label>
            Community code
            <input value={code} onChange={(event) => setCode(event.target.value)} />
          </label>
          <label>
            Action
            <select value={action} onChange={(event) => setAction(event.target.value)}>
              {ACTIONS.map((item) => (
                <option key={item} value={item}>
                  {item.replaceAll('_', ' ')}
                </option>
              ))}
            </select>
          </label>
        </div>
        {error ? <p className="error">{error}</p> : null}
        {message ? <p className="success">{message}</p> : null}
        <button type="button" onClick={submit} disabled={busy || !summary}>
          {busy ? 'Recording...' : 'Record anonymous pledge'}
        </button>
      </section>
      {summary ? (
        <section className="card">
          <h2>Weekly aggregate</h2>
          <p>{summary.message || 'No aggregate is visible yet.'}</p>
          <ul>
            {Object.entries(summary.action_counts).map(([name, count]) => (
              <li key={name}>
                {name.replaceAll('_', ' ')}: {count}
              </li>
            ))}
          </ul>
          <p className="muted">Privacy threshold: {summary.threshold} contributors.</p>
        </section>
      ) : null}
    </div>
  )
}

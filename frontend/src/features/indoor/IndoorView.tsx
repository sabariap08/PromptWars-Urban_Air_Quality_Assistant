import { useCallback, useEffect, useRef, useState } from 'react'
import { ApiError, indoorAudit } from '../../api/client'
import type { Household, IndoorAudit } from '../../types/api'
import { FixList } from './components/FixList'
import { VentilationTiming } from './components/VentilationTiming'

type Props = { household: Household; active?: boolean }

function AuditHeader({
  error,
  busy,
  onRefresh,
}: {
  error: string
  busy: boolean
  onRefresh: () => void
}) {
  return (
    <section className="card">
      <div className="row row--between">
        <div>
          <h2>Indoor source audit</h2>
          <p className="muted">
            Ranked by benefit, cost, effort and evidence. No indoor AQI is measured.
          </p>
        </div>
        <button type="button" onClick={onRefresh} disabled={busy}>
          {busy ? 'Checking...' : 'Refresh'}
        </button>
      </div>
      {error ? (
        <p className="error" role="alert">
          {error}
        </p>
      ) : null}
      <div aria-live="polite" className="sr-only">
        {busy ? 'Loading indoor audit' : ''}
      </div>
    </section>
  )
}

/**
 * Audits indoor source controls without claiming to measure indoor AQI.
 * @param household - Household whose housing and coordinates are audited.
 * @param active - Whether the containing tab panel is visible.
 * @returns Fix and ventilation cards; failed audits surface an inline error.
 */
export function IndoorView({ household, active = true }: Props) {
  const [result, setResult] = useState<IndoorAudit | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const loadedHousehold = useRef<Household | null>(null)

  const load = useCallback(async () => {
    setBusy(true)
    setError('')
    try {
      const loaded = await indoorAudit({
        housing: household.housing,
        lat: household.location.lat,
        lon: household.location.lon,
      })
      setResult(loaded)
      loadedHousehold.current = household
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'Indoor audit failed.')
    } finally {
      setBusy(false)
    }
  }, [household])

  useEffect(() => {
    if (!active || loadedHousehold.current === household) return
    void load()
  }, [active, household, load])

  return (
    <div className="stack">
      <AuditHeader error={error} busy={busy} onRefresh={load} />
      {result ? (
        <>
          <FixList fixes={result.fixes ?? []} />
          <VentilationTiming ventilation={result.ventilation ?? null} note={result.note ?? ''} />
        </>
      ) : null}
    </div>
  )
}

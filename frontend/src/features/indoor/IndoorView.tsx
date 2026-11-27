import { useCallback, useEffect, useState } from 'react'
import { ApiError, indoorAudit } from '../../api/client'
import type { Household, IndoorAudit } from '../../types/api'
import { formatTime } from '../../utils/format'

type Props = { household: Household }

export function IndoorView({ household }: Props) {
  const [result, setResult] = useState<IndoorAudit | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const load = useCallback(async () => {
    setBusy(true)
    setError('')
    try {
      setResult(
        await indoorAudit({
          housing: household.housing,
          lat: household.location.lat,
          lon: household.location.lon,
        }),
      )
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'Indoor audit failed.')
    } finally {
      setBusy(false)
    }
  }, [household])

  useEffect(() => {
    void load()
  }, [load])

  const fixes = result?.fixes ?? []

  return (
    <div className="stack">
      <section className="card">
        <div className="row row--between">
          <div>
            <h2>Indoor source audit</h2>
            <p className="muted">Ranked by benefit, cost, effort and evidence. No indoor AQI is measured.</p>
          </div>
          <button type="button" onClick={load} disabled={busy}>
            {busy ? 'Checking...' : 'Refresh'}
          </button>
        </div>
        {error ? <p className="error" role="alert">{error}</p> : null}
        <div aria-live="polite" className="sr-only">{busy ? 'Loading indoor audit' : ''}</div>
      </section>
      {result ? (
        <>
          <section className="card">
            <h2>Suggested fixes</h2>
            {fixes.length ? (
              <div className="stack">
                {fixes.map((fix) => (
                  <article className="recommendation" key={fix.rule_id}>
                    <div className="row row--between">
                      <h3>{fix.recommendation}</h3>
                      <span className="pill">{fix.cost_tier} cost</span>
                    </div>
                    <p>
                      Benefit: {fix.benefit} • Effort: {fix.effort} • Evidence: {fix.evidence_level}
                    </p>
                    <p className="muted">Source: {fix.source}</p>
                    <p className="muted">Caveat: {fix.caveat}</p>
                  </article>
                ))}
              </div>
            ) : (
              <p>No source rules triggered for this housing profile.</p>
            )}
          </section>
          <section className="card">
            <h2>Ventilation timing</h2>
            {result.ventilation ? (
              <>
                <p>{result.ventilation.advice}</p>
                <p className="muted">
                  Modeled outdoor PM2.5: {result.ventilation.mean_pm25} ({result.ventilation.category_code})
                </p>
                <p className="muted">
                  Window: {formatTime(result.ventilation.start)} to {formatTime(result.ventilation.end)}
                </p>
              </>
            ) : (
              <p>Not enough reliable hourly data to suggest a window.</p>
            )}
            <p className="muted">{result.note}</p>
          </section>
        </>
      ) : null}
    </div>
  )
}

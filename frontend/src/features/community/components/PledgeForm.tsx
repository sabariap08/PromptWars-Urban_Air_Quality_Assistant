const ACTIONS = [
  'IN-VENT-001',
  'IN-COOK-001',
  'IN-SWEEP-001',
  'IN-FILT-001',
  'MODE-CYCLE',
  'MODE-TRANSIT',
]

type Props = {
  code: string
  action: string
  onCode: (value: string) => void
  onAction: (value: string) => void
  onSubmit: () => void
  error: string
  message: string
  busy: boolean
  canSubmit: boolean
}

/**
 * Collects a community code and anonymous action pledge.
 * @param props - Controlled form values, callbacks and status text.
 * @returns A form card; submission is disabled until a summary is loaded.
 */
export function PledgeForm({
  code,
  action,
  onCode,
  onAction,
  onSubmit,
  error,
  message,
  busy,
  canSubmit,
}: Props) {
  return (
    <section className="card">
      <h2>Community pledge</h2>
      <p className="muted">
        Only weekly action counts are published. Counts below the privacy threshold are hidden.
      </p>
      <div className="grid grid--2">
        <label>
          Community code
          <input value={code} onChange={(event) => onCode(event.target.value)} />
        </label>
        <label>
          Action
          <select value={action} onChange={(event) => onAction(event.target.value)}>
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
      <button type="button" onClick={onSubmit} disabled={busy || !canSubmit}>
        {busy ? 'Recording...' : 'Record anonymous pledge'}
      </button>
    </section>
  )
}

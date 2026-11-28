import type { Status } from '../types/api'

type Props = { status: Status | null; ready: boolean; onReset: () => void }

/**
 * Renders the application title and status controls.
 * @param status - Backend status used for demo/AI pills.
 * @param ready - Whether a household session is active.
 * @param onReset - Callback starting a new household.
 * @returns A header with status pills and reset button.
 */
export function AppHeader({ status, ready, onReset }: Props) {
  return (
    <header className="topbar">
      <div>
        <h1>Urban Air Quality Assistant</h1>
        <p>Household decisions for winter smog, with ranges and evidence.</p>
      </div>
      <div className="row">
        {status?.demo_mode ? <span className="pill pill--warning">demo mode</span> : null}
        {status?.ai === 'fallback' ? <span className="pill">no AI configured</span> : null}
        {ready ? (
          <button type="button" onClick={onReset}>
            New household
          </button>
        ) : null}
      </div>
    </header>
  )
}

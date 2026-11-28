type Props = { error: string; busy: boolean; onSubmit: () => void }

/**
 * Renders the shared validation alert and save button.
 * @param error - Current validation or API error text.
 * @param busy - Whether creation is in progress.
 * @param onSubmit - Callback starting household creation.
 * @returns An alert and submit button; no failure modes of its own.
 */
export function FormActions({ error, busy, onSubmit }: Props) {
  return (
    <>
      {error ? (
        <p id="onboarding-error" className="error" role="alert">
          {error}
        </p>
      ) : null}
      <button type="button" onClick={onSubmit} disabled={busy}>
        {busy ? 'Saving...' : 'Save household and build plan'}
      </button>
    </>
  )
}

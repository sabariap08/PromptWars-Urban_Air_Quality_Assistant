import { useEffect, useRef } from 'react'
import type { FieldError } from '../validation/validateHouseholdDraft'

type Props = { errors: FieldError[]; busy: boolean; onSubmit: () => void }

/**
 * Renders the shared validation alert and save button.
 * @param errors - Typed validation or API errors.
 * @param busy - Whether creation is in progress.
 * @param onSubmit - Callback starting household creation.
 * @returns An alert that takes focus when errors change and a submit button.
 */
export function FormActions({ errors, busy, onSubmit }: Props) {
  const summary = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (errors.length) summary.current?.focus()
  }, [errors])

  return (
    <>
      {errors.length ? (
        <div id="onboarding-error" ref={summary} className="error" role="alert" tabIndex={-1}>
          <ul>
            {errors.map((error) => (
              <li key={`${error.field}:${error.code}`}>{error.message}</li>
            ))}
          </ul>
        </div>
      ) : null}
      <button type="button" onClick={onSubmit} disabled={busy}>
        {busy ? 'Saving...' : 'Save household and build plan'}
      </button>
    </>
  )
}

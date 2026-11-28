type Props = {
  value: string
  onChange: (value: string) => void
  invalid: boolean
  errorId: string
}

/**
 * Renders the optional community code field.
 * @param value - Current community code.
 * @param onChange - Callback updating the code.
 * @param invalid - Whether the shared error refers to this field.
 * @param errorId - Id of the shared error element.
 * @returns A labelled community section; no failure modes.
 */
export function CommunityFields({ value, onChange, invalid, errorId }: Props) {
  return (
    <section className="card" aria-labelledby="community-heading">
      <h2 id="community-heading">Community</h2>
      <label htmlFor="community-code">
        Community code (optional)
        <input
          id="community-code"
          value={value}
          onChange={(event) => onChange(event.target.value)}
          aria-invalid={invalid}
          aria-describedby={invalid ? errorId : undefined}
        />
      </label>
      <p className="muted">Pledges are stored as counts only. Nothing identifies your household.</p>
    </section>
  )
}

import type { HouseholdInput } from '../../../types/api'
import { CHECKS } from '../constants/housing'

type Props = {
  housing: HouseholdInput['housing']
  onChange: (h: HouseholdInput['housing']) => void
}

/**
 * Renders indoor-source checkboxes.
 * @param housing - Current housing values.
 * @param onChange - Callback receiving updated housing values.
 * @returns A checkbox fieldset; no failure modes.
 */
export function HousingChecks({ housing, onChange }: Props) {
  return (
    <fieldset>
      <legend>Indoor sources and controls</legend>
      <div className="check-grid">
        {CHECKS.map((check) => (
          <label className="checkbox" key={check.key} htmlFor={`housing-${check.key}`}>
            <input
              id={`housing-${check.key}`}
              type="checkbox"
              checked={check.isChecked(housing)}
              onChange={(event) => onChange(check.withValue(housing, event.target.checked))}
            />
            {check.label}
          </label>
        ))}
      </div>
    </fieldset>
  )
}

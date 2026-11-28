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
        {CHECKS.map(([key, label]) => (
          <label className="checkbox" key={key} htmlFor={`housing-${key}`}>
            <input
              id={`housing-${key}`}
              type="checkbox"
              checked={housing[key]}
              onChange={(event) => onChange({ ...housing, [key]: event.target.checked })}
            />
            {label}
          </label>
        ))}
      </div>
    </fieldset>
  )
}

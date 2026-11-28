import type { Fuel, Heating, HouseholdInput, Ventilation } from '../../../types/api'
import { FUELS, HEATING_TYPES, VENTILATION } from '../constants/housing'

type Props = {
  housing: HouseholdInput['housing']
  onChange: (h: HouseholdInput['housing']) => void
}

function HousingSelect({
  id,
  label,
  value,
  options,
  onChange,
}: {
  id: string
  label: string
  value: string
  options: readonly string[]
  onChange: (value: string) => void
}) {
  return (
    <label htmlFor={id}>
      {label}
      <select id={id} value={value} onChange={(event) => onChange(event.target.value)}>
        {options.map((option) => (
          <option key={option} value={option}>
            {option}
          </option>
        ))}
      </select>
    </label>
  )
}

/**
 * Renders ventilation, fuel and heating selects.
 * @param housing - Current housing values.
 * @param onChange - Callback receiving updated housing values.
 * @returns Three labelled selects; no failure modes.
 */
export function HousingSelects({ housing, onChange }: Props) {
  return (
    <fieldset>
      <legend>Ventilation and fuels</legend>
      <div className="grid grid--3">
        <HousingSelect
          id="housing-ventilation"
          label="Ventilation"
          value={housing.ventilation}
          options={VENTILATION}
          onChange={(value) => onChange({ ...housing, ventilation: value as Ventilation })}
        />
        <HousingSelect
          id="housing-fuel"
          label="Cooking fuel"
          value={housing.cooking_fuel}
          options={FUELS}
          onChange={(value) => onChange({ ...housing, cooking_fuel: value as Fuel })}
        />
        <HousingSelect
          id="housing-heating"
          label="Heating"
          value={housing.heating_type}
          options={HEATING_TYPES}
          onChange={(value) => onChange({ ...housing, heating_type: value as Heating })}
        />
      </div>
    </fieldset>
  )
}

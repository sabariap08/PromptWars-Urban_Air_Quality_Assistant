import type { Fuel, Heating, HouseholdInput, Ventilation } from '../../../types/api'

const FUELS: Fuel[] = ['electricity', 'lpg', 'biomass', 'kerosene']
const HEATING_TYPES: Heating[] = ['none', 'electric', 'lpg', 'coal', 'charcoal', 'wood']
const VENTILATION: Ventilation[] = ['rarely', 'sometimes', 'often', 'always']
const CHECKS: Array<[keyof Pick<HouseholdInput['housing'], 'gaps' | 'cooking_exhaust' | 'incense_or_coils' | 'dry_sweeping' | 'purifier' | 'indoor_smoking'>, string]> = [
  ['gaps', 'Gaps or leaks'],
  ['cooking_exhaust', 'Cooking exhaust'],
  ['incense_or_coils', 'Incense or coils'],
  ['dry_sweeping', 'Dry sweeping'],
  ['purifier', 'Purifier available'],
  ['indoor_smoking', 'Indoor smoking'],
]

type Props = { housing: HouseholdInput['housing']; onChange: (h: HouseholdInput['housing']) => void }

export function HousingFields({ housing, onChange }: Props) {
  return (
    <section className="card" aria-labelledby="housing-heading">
      <h2 id="housing-heading">Indoor sources</h2>
      <fieldset>
        <legend>Ventilation and fuels</legend>
        <div className="grid grid--3">
          <label htmlFor="housing-ventilation">Ventilation
            <select id="housing-ventilation" value={housing.ventilation} onChange={(e) => onChange({ ...housing, ventilation: e.target.value as Ventilation })}>
              {VENTILATION.map((v) => <option key={v} value={v}>{v}</option>)}
            </select>
          </label>
          <label htmlFor="housing-fuel">Cooking fuel
            <select id="housing-fuel" value={housing.cooking_fuel} onChange={(e) => onChange({ ...housing, cooking_fuel: e.target.value as Fuel })}>
              {FUELS.map((v) => <option key={v} value={v}>{v}</option>)}
            </select>
          </label>
          <label htmlFor="housing-heating">Heating
            <select id="housing-heating" value={housing.heating_type} onChange={(e) => onChange({ ...housing, heating_type: e.target.value as Heating })}>
              {HEATING_TYPES.map((v) => <option key={v} value={v}>{v}</option>)}
            </select>
          </label>
        </div>
      </fieldset>
      <fieldset>
        <legend>Indoor sources and controls</legend>
        <div className="check-grid">
          {CHECKS.map(([key, label]) => (
            <label className="checkbox" key={key} htmlFor={`housing-${key}`}>
              <input id={`housing-${key}`} type="checkbox" checked={housing[key]} onChange={(e) => onChange({ ...housing, [key]: e.target.checked })} />
              {label}
            </label>
          ))}
        </div>
      </fieldset>
    </section>
  )
}

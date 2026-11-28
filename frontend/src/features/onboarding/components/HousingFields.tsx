import type { HouseholdInput } from '../../../types/api'
import { HousingChecks } from './HousingChecks'
import { HousingSelects } from './HousingSelects'

type Props = {
  housing: HouseholdInput['housing']
  onChange: (h: HouseholdInput['housing']) => void
}

/**
 * Renders fuel, heating, ventilation and indoor-source controls.
 * @param housing - Current housing values.
 * @param onChange - Callback receiving updated housing values.
 * @returns A labelled fieldset section; no failure modes.
 */
export function HousingFields({ housing, onChange }: Props) {
  return (
    <section className="card" aria-labelledby="housing-heading">
      <h2 id="housing-heading">Indoor sources</h2>
      <HousingSelects housing={housing} onChange={onChange} />
      <HousingChecks housing={housing} onChange={onChange} />
    </section>
  )
}

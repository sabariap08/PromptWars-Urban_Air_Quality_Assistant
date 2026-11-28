import type { Fuel, Heating, HouseholdInput, Ventilation } from '../../../types/api'

export const FUELS: Fuel[] = ['electricity', 'lpg', 'biomass', 'kerosene']
export const HEATING_TYPES: Heating[] = ['none', 'electric', 'lpg', 'coal', 'charcoal', 'wood']
export const VENTILATION: Ventilation[] = ['rarely', 'sometimes', 'often', 'always']

export type HousingCheckKey = keyof Pick<
  HouseholdInput['housing'],
  'gaps' | 'cooking_exhaust' | 'incense_or_coils' | 'dry_sweeping' | 'purifier' | 'indoor_smoking'
>

export const CHECKS: Array<[HousingCheckKey, string]> = [
  ['gaps', 'Gaps or leaks'],
  ['cooking_exhaust', 'Cooking exhaust'],
  ['incense_or_coils', 'Incense or coils'],
  ['dry_sweeping', 'Dry sweeping'],
  ['purifier', 'Purifier available'],
  ['indoor_smoking', 'Indoor smoking'],
]

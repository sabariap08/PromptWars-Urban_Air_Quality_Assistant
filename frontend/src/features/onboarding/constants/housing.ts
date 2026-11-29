import type { HouseholdInput } from '../../../types/api'

type Housing = HouseholdInput['housing']

export type HousingCheck = {
  key: string
  label: string
  isChecked: (housing: Housing) => boolean
  withValue: (housing: Housing, checked: boolean) => Housing
}

export const FUELS: HouseholdInput['housing']['cooking_fuel'][] = [
  'electricity',
  'lpg',
  'biomass',
  'kerosene',
]
export const HEATING_TYPES: HouseholdInput['housing']['heating_type'][] = [
  'none',
  'electric',
  'lpg',
  'coal',
  'charcoal',
  'wood',
]
export const VENTILATION: HouseholdInput['housing']['ventilation'][] = [
  'rarely',
  'sometimes',
  'often',
  'always',
]

export const CHECKS: HousingCheck[] = [
  {
    key: 'gaps',
    label: 'Gaps or leaks',
    isChecked: (housing) => housing.gaps,
    withValue: (housing, checked) => ({ ...housing, gaps: checked }),
  },
  {
    key: 'cooking_exhaust',
    label: 'Cooking exhaust',
    isChecked: (housing) => housing.cooking_exhaust,
    withValue: (housing, checked) => ({ ...housing, cooking_exhaust: checked }),
  },
  {
    key: 'incense_or_coils',
    label: 'Incense or coils',
    isChecked: (housing) => housing.incense_or_coils,
    withValue: (housing, checked) => ({ ...housing, incense_or_coils: checked }),
  },
  {
    key: 'dry_sweeping',
    label: 'Dry sweeping',
    isChecked: (housing) => housing.dry_sweeping,
    withValue: (housing, checked) => ({ ...housing, dry_sweeping: checked }),
  },
  {
    key: 'purifier',
    label: 'Purifier available',
    isChecked: (housing) => housing.purifier,
    withValue: (housing, checked) => ({ ...housing, purifier: checked }),
  },
  {
    key: 'indoor_smoking',
    label: 'Indoor smoking',
    isChecked: (housing) => housing.indoor_smoking,
    withValue: (housing, checked) => ({ ...housing, indoor_smoking: checked }),
  },
]

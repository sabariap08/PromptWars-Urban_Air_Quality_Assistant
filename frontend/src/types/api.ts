import type { components } from './api.generated'

type Schema<K extends keyof components['schemas']> = components['schemas'][K]

export type Range = Schema<'Range'>
export type AgeBand = Schema<'Member'>['age_band']
export type Activity = Schema<'Routine'>['activity']
export type Mode = Schema<'Routine'>['mode']
export type Fuel = Schema<'Housing'>['cooking_fuel']
export type Heating = Schema<'Housing'>['heating_type']
export type Ventilation = Schema<'Housing'>['ventilation']

export type MemberInput = Schema<'Member'>
export type RoutineInput = Schema<'Routine'>
export type HousingInput = Schema<'Housing'>
export type HouseholdInput = Omit<Schema<'HouseholdCreate'>, 'routines'> & {
  routines: RoutineInput[]
}
export type Household = Omit<
  Schema<'HouseholdOut'>,
  'location' | 'members' | 'routines' | 'housing' | 'community_code' | 'timezone_defaulted'
> & {
  location: Schema<'Location'>
  members: MemberInput[]
  routines: RoutineInput[]
  housing: HousingInput
  community_code: string | null
  timezone_defaulted?: boolean
}

export type LocationResult = Schema<'LocationResult'>
export type AqiResult = Schema<'AqiResult'>
export type ForecastHour = Schema<'HourOut'>
export type Forecast = Omit<
  Schema<'ForecastOut'>,
  'timezone' | 'now_label' | 'fetched_at_label' | 'timezone_abbreviation' | 'warnings'
> & {
  timezone?: string | null
  now_label?: string | null
  fetched_at_label?: string
  timezone_abbreviation?: string
  warnings: string[]
}

export type Evidence = Schema<'Evidence'>
export type RecommendationKind = Schema<'Recommendation'>['kind']
export type Recommendation = Schema<'Recommendation'>
export type Narration = Schema<'NarrationOut'>
export type ImpactLedger = Schema<'ImpactLedger'>
export type Plan = Omit<Schema<'PlanOut'>, 'generated_at_label'> & { generated_at_label?: string }

export type ModeResult = Schema<'ModeResult'>
export type Simulation = Schema<'SimulateOut'>
export type IndoorFix = Schema<'IndoorFix'>
export type IndoorAudit = Schema<'IndoorAuditOut'>
export type CommunitySummary = Omit<Schema<'CommunitySummary'>, 'action_counts'> & {
  action_counts: Record<string, number>
}
export type AskAnswer = Schema<'AskOut'>
export type ProfileParseRequest = Schema<'ProfileParseRequest'>
export type ProfileParse = Omit<Schema<'ProfileParseOut'>, 'profile'> & {
  profile: Household
}
export type Status = Schema<'StatusOut'>

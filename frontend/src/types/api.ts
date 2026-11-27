export type Range = { low: number; high: number }

export type AgeBand = 'child' | 'teen' | 'adult' | 'elderly'
export type Activity =
  | 'outdoor_play'
  | 'school_commute'
  | 'work_commute'
  | 'exercise'
  | 'errands'
  | 'gardening'
export type Mode =
  | 'walk'
  | 'cycle'
  | 'two_wheeler'
  | 'car'
  | 'auto_rickshaw'
  | 'bus'
  | 'metro'
  | 'indoor'
export type Fuel = 'electricity' | 'lpg' | 'biomass' | 'kerosene'
export type Heating = 'none' | 'electric' | 'lpg' | 'coal' | 'charcoal' | 'wood'
export type Ventilation = 'rarely' | 'sometimes' | 'often' | 'always'

export type MemberInput = { id: string; age_band: AgeBand; sensitive: boolean }
export type RoutineInput = {
  id: string
  member_id: string
  activity: Activity
  duration_min: number
  usual_start: string
  window_start: string
  window_end: string
  mode: Mode
  distance_km: number
  flexible: boolean
}
export type HousingInput = {
  ventilation: Ventilation
  gaps: boolean
  cooking_fuel: Fuel
  cooking_exhaust: boolean
  incense_or_coils: boolean
  dry_sweeping: boolean
  heating_type: Heating
  purifier: boolean
  indoor_smoking: boolean
}
export type HouseholdInput = {
  location: { display_name: string; lat: number; lon: number; timezone?: string | null }
  members: MemberInput[]
  routines: RoutineInput[]
  housing: HousingInput
  community_code: string | null
}

export type Household = HouseholdInput & {
  id: string
  token?: string | null
  created_at: string
  updated_at: string
  last_seen_at: string
}

export type LocationResult = {
  id: number
  name: string
  latitude: number
  longitude: number
  country?: string | null
  admin1?: string | null
  timezone?: string | null
}

export type AqiResult = {
  value: number | null
  category: string
  category_code: string
  dominant_pollutant: string | null
  label: string
  window_label?: string | null
  sub_indices: Record<string, number>
  window_end: string | null
  pollutants_used: number
  completeness: number
  reasons: string[]
}

export type ForecastHour = {
  timestamp: string
  suspect?: string[]
  pm2_5: number | null
  pm10: number | null
  nitrogen_dioxide: number | null
  sulphur_dioxide: number | null
  ozone: number | null
  carbon_monoxide: number | null
  temperature_2m: number | null
  relative_humidity_2m: number | null
  wind_speed_10m: number | null
  boundary_layer_height: number | null
}

export type Forecast = {
  location: Record<string, unknown>
  fetched_at: string
  provenance: string
  source: string
  completeness: number
  stale: boolean
  data_age_minutes: number
  demo: boolean
  low_confidence: boolean
  aqi: AqiResult
  timezone?: string | null
  timezone_defaulted?: boolean
  now_label?: string | null
  hours: ForecastHour[]
  warnings: string[]
}

export type Evidence = {
  rule_id: string
  sources: string[]
  provenance: string
  fetched_at: string
  assumptions: string[]
}

export type RecommendationKind = 'shift' | 'commute' | 'indoor' | 'window' | 'community' | 'general' | 'keep'

export type Recommendation = {
  item_id: string
  kind: RecommendationKind
  member_id: string | null
  action: string
  facts: Record<string, unknown>
  evidence: Evidence
  assumptions: string[]
  confidence: 'high' | 'medium' | 'low'
  impact: {
    exposure_index?: Range | null
    relative_change?: Range | null
    co2e_g?: Range | null
    note?: string | null
  }
  rank: number
}

export type Narration = {
  summary: string
  items: Array<Record<string, unknown>>
  caveats: string[]
  followups: string[]
  mode: 'ai' | 'fallback'
  reason_code: string | null
}

export type ImpactLedger = {
  baseline_exposure: Range
  plan_exposure: Range
  relative_change: Range
  co2e_avoided_g: Range
  weekly_exposure_saving: Range
  uncertain_benefit: boolean
  assumptions: string[]
  limitations: string[]
}

export type Plan = {
  id: string
  household_id: string
  generated_at: string
  location: Record<string, unknown>
  data_notes: Record<string, unknown>
  aqi: AqiResult
  recommendations: Recommendation[]
  impact: ImpactLedger
  narration: Narration
  status: Record<string, unknown>
}

export type ModeResult = {
  mode: string
  time_min: number
  exposure: Range
  co2e_g: Range
  rank: number
  note: string
}

export type Simulation = {
  household_id: string
  routine_id: string
  modes: ModeResult[]
  difference: Record<string, number>
  assumptions: string[]
  limitations: string[]
}

export type IndoorFix = {
  rule_id: string
  recommendation: string
  score: number
  benefit: string
  cost_tier: string
  effort: string
  evidence_level: string
  source: string
  caveat: string
}

export type IndoorAudit = {
  fixes: IndoorFix[]
  ventilation: {
    start: string
    end: string
    mean_pm25: number
    category_code: string
    advice: string
  } | null
  note: string
}

export type CommunitySummary = {
  visible: boolean
  action_counts: Record<string, number>
  threshold: number
  message: string
}

export type AskAnswer = {
  answer: string
  evidence_ids: string[]
  needs_clarification: boolean
  mode: 'ai' | 'fallback' | 'refusal'
}

export type Status = {
  app_env: string
  database: string
  ai: string
  air_provider: string
  last_forecast_age_minutes: number | null
  demo_mode: boolean
}

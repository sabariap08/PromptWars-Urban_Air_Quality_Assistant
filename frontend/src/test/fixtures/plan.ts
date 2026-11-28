import type { Plan } from '../../types/api'
import { forecast } from './forecast'

export const plan: Plan = {
  id: 'p-1',
  household_id: 'h-1',
  generated_at: '2026-11-27T00:00:00Z',
  location: {},
  data_notes: {
    label: 'CPCB-style AQI, indicative (modeled)',
    provenance: 'modeled',
    outlook: 'Unhealthy through morning',
  },
  aqi: forecast.aqi,
  recommendations: [
    {
      item_id: 'shift-r1',
      kind: 'shift',
      member_id: 'adult-1',
      action: 'Move this activity to 07:30 IST (about 18% lower modeled exposure).',
      facts: { usual_start: '09:00', suggested_start: '07:30' },
      evidence: {
        rule_id: 'PLAN-SHIFT-SHIFT',
        sources: ['Open-Meteo Air Quality API'],
        provenance: 'modeled',
        fetched_at: '2026-11-27T00:00:00Z',
        assumptions: ['Forecasts are modeled and can be wrong.'],
      },
      assumptions: ['whole-duration hourly means'],
      confidence: 'medium',
      impact: {
        exposure_index: { low: 80, high: 110 },
        relative_change: { low: -0.22, high: -0.14 },
      },
      rank: 1,
    },
    {
      item_id: 'indoor-001',
      kind: 'indoor',
      member_id: null,
      action: 'Use the kitchen exhaust while cooking.',
      facts: {},
      evidence: {
        rule_id: 'IN-COOK-EXHAUST',
        sources: ['indoor source rules'],
        provenance: 'rule-based',
        fetched_at: '2026-11-27T00:00:00Z',
        assumptions: ['no indoor AQI is claimed'],
      },
      assumptions: [],
      confidence: 'medium',
      impact: { note: 'Source reduction; magnitude not measured.' },
      rank: 2,
    },
  ],
  impact: {
    baseline_exposure: { low: 100, high: 140 },
    plan_exposure: { low: 80, high: 110 },
    relative_change: { low: -0.22, high: -0.14 },
    co2e_avoided_g: { low: 0, high: 400 },
    weekly_exposure_saving: { low: 100, high: 200 },
    uncertain_benefit: false,
    assumptions: ['illustrative day'],
    limitations: ['not a health outcome'],
  },
  narration: {
    summary: 'Short plan summary.',
    items: [],
    caveats: ['No medical advice is given.'],
    followups: [],
    mode: 'fallback',
    reason_code: 'NO_AI',
  },
  status: {
    demo_data: false,
    low_confidence: false,
    ai_mode: 'fallback',
  },
}

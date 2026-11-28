import { createPlan, getForecast, getHousehold } from '../../api/client'
import type { Forecast, Household, Plan } from '../../types/api'

type Bundle = { household: Household; forecast: Forecast; plan: Plan }

/**
 * Loads a household and builds its plan from the latest forecast.
 * @param id - Household identifier.
 * @param token - One-time access token sent on private requests.
 * @returns The household with token, forecast and generated plan.
 * @throws {ApiError} When any private request or the forecast request fails.
 */
export async function loadPlanBundle(id: string, token: string): Promise<Bundle> {
  const loaded = await getHousehold(id, token)
  const [loadedForecast, loadedPlan] = await Promise.all([
    getForecast(loaded.location.lat, loaded.location.lon),
    createPlan(id, token),
  ])
  return {
    household: { ...loaded, token },
    forecast: loadedForecast,
    plan: loadedPlan,
  }
}

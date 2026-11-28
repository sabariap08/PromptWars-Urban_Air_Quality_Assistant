/**
 * Typed endpoint helpers: parameters are encoded, tokens are scoped to private calls,
 * and every helper rejects with ApiError on timeout, network failure, or non-2xx responses.
 */
import type {
  AskAnswer,
  CommunitySummary,
  Forecast,
  Household,
  HouseholdInput,
  IndoorAudit,
  LocationResult,
  Mode,
  Plan,
  ProfileParse,
  ProfileParseRequest,
  Simulation,
  Status,
} from '../types/api'
import { jsonBody, request } from './request'

type SimulateBody = {
  routine_id: string
  option_a: Mode
  option_b: Mode
  distance_km: number
}

/** Fetches service capability status. */
export function getStatus(): Promise<Status> {
  return request<Status>('/status')
}

/** Searches locations by name. */
export function searchLocations(query: string): Promise<LocationResult[]> {
  return request<LocationResult[]>(`/locations/search?q=${encodeURIComponent(query)}`)
}

/** Creates a household and returns its access token on success. */
export function createHousehold(body: HouseholdInput): Promise<Household> {
  return request<Household>('/households', jsonBody(body))
}

/** Parses free-text household answers into a structured profile. */
export function parseProfile(body: ProfileParseRequest): Promise<ProfileParse> {
  return request<ProfileParse>('/profile/parse', jsonBody(body))
}

/** Loads a household using its one-time access token. */
export function getHousehold(id: string, token: string): Promise<Household> {
  return request<Household>(`/households/${encodeURIComponent(id)}`, {}, token)
}

/** Loads the modeled hourly forecast for a coordinate pair. */
export function getForecast(lat: number, lon: number): Promise<Forecast> {
  return request<Forecast>(`/air/forecast?lat=${lat}&lon=${lon}`)
}

/** Builds a plan for a household using its access token. */
export function createPlan(id: string, token: string, userNote = ''): Promise<Plan> {
  return request<Plan>(
    `/households/${encodeURIComponent(id)}/plan`,
    jsonBody({ user_note: userNote }),
    token,
  )
}

/** Compares two travel choices through the backend simulator. */
export function simulate(id: string, token: string, body: SimulateBody): Promise<Simulation> {
  return request<Simulation>(
    `/households/${encodeURIComponent(id)}/simulate`,
    jsonBody(body),
    token,
  )
}

/** Audits indoor source controls for a housing profile and location. */
export function indoorAudit(body: {
  housing: HouseholdInput['housing']
  lat: number
  lon: number
}): Promise<IndoorAudit> {
  return request<IndoorAudit>('/indoor/audit', jsonBody(body))
}

/** Records an anonymous community pledge and returns the updated summary. */
export function pledge(
  id: string,
  token: string,
  body: { community_code: string; action_id: string },
): Promise<{ recorded: boolean; summary: CommunitySummary }> {
  return request<{ recorded: boolean; summary: CommunitySummary }>(
    `/households/${encodeURIComponent(id)}/pledges`,
    jsonBody(body),
    token,
  )
}

/** Loads the privacy-thresholded weekly aggregate for a community code. */
export function communitySummary(code: string): Promise<CommunitySummary> {
  return request<CommunitySummary>(`/community/${encodeURIComponent(code)}/summary`)
}

/** Asks a bounded question about the current plan. */
export function ask(id: string, token: string, question: string): Promise<AskAnswer> {
  return request<AskAnswer>(
    `/households/${encodeURIComponent(id)}/ask`,
    jsonBody({ question }),
    token,
  )
}

import type {
  AskAnswer,
  CommunitySummary,
  Forecast,
  Household,
  HouseholdInput,
  IndoorAudit,
  LocationResult,
  Plan,
  Simulation,
  Status,
} from '../types/api'

const API_BASE = import.meta.env.VITE_API_URL ?? '/api/v1'
const REQUEST_TIMEOUT_MS = 15_000

export class ApiError extends Error {
  readonly code: string
  readonly status: number
  readonly details: unknown

  constructor(status: number, code: string, message: string, details?: unknown) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.details = details
  }
}

async function request<T>(
  path: string,
  options: RequestInit = {},
  token?: string | null,
  timeoutMs = REQUEST_TIMEOUT_MS,
): Promise<T> {
  const headers = new Headers(options.headers)
  if (options.body) headers.set('Content-Type', 'application/json')
  if (token) headers.set('Authorization', `Bearer ${token}`)

  const controller = new AbortController()
  const timeout = setTimeout(() => controller.abort(), timeoutMs)
  const onAbort = () => controller.abort()
  if (options.signal) {
    if (options.signal.aborted) controller.abort()
    else options.signal.addEventListener('abort', onAbort, { once: true })
  }

  let response: Response
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers,
      credentials: 'omit',
      signal: controller.signal,
    })
  } catch (caught) {
    if (caught instanceof DOMException && caught.name === 'AbortError') {
      throw new ApiError(0, 'REQUEST_TIMEOUT', 'The request took too long. Please try again.')
    }
    throw new ApiError(0, 'NETWORK_ERROR', 'The service is unreachable. Please try again.')
  } finally {
    clearTimeout(timeout)
    options.signal?.removeEventListener('abort', onAbort)
  }

  const payload: unknown = await response.json().catch(() => null)
  if (!response.ok) {
    const envelope = (payload ?? {}) as { error?: { code?: string; message?: string }; details?: unknown }
    throw new ApiError(
      response.status,
      envelope.error?.code ?? 'REQUEST_FAILED',
      envelope.error?.message ?? 'The request could not be completed.',
      envelope.details,
    )
  }
  return payload as T
}

function jsonBody(value: unknown): RequestInit {
  return { method: 'POST', body: JSON.stringify(value) }
}

export function getStatus(): Promise<Status> {
  return request<Status>('/status')
}

export function searchLocations(query: string): Promise<LocationResult[]> {
  return request<LocationResult[]>(`/locations/search?q=${encodeURIComponent(query)}`)
}

export function createHousehold(body: HouseholdInput): Promise<Household> {
  return request<Household>('/households', jsonBody(body))
}

export function getHousehold(id: string, token: string): Promise<Household> {
  return request<Household>(`/households/${encodeURIComponent(id)}`, {}, token)
}

export function getForecast(lat: number, lon: number): Promise<Forecast> {
  return request<Forecast>(`/air/forecast?lat=${lat}&lon=${lon}`)
}

export function createPlan(id: string, token: string, userNote = ''): Promise<Plan> {
  return request<Plan>(
    `/households/${encodeURIComponent(id)}/plan`,
    jsonBody({ user_note: userNote }),
    token,
  )
}

export function simulate(
  id: string,
  token: string,
  body: { routine_id: string; option_a: string; option_b: string; distance_km: number },
): Promise<Simulation> {
  return request<Simulation>(
    `/households/${encodeURIComponent(id)}/simulate`,
    jsonBody(body),
    token,
  )
}

export function indoorAudit(
  body: { housing: HouseholdInput['housing']; lat: number; lon: number },
): Promise<IndoorAudit> {
  return request<IndoorAudit>('/indoor/audit', jsonBody(body))
}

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

export function communitySummary(code: string): Promise<CommunitySummary> {
  return request<CommunitySummary>(`/community/${encodeURIComponent(code)}/summary`)
}

export function ask(
  id: string,
  token: string,
  question: string,
): Promise<AskAnswer> {
  return request<AskAnswer>(
    `/households/${encodeURIComponent(id)}/ask`,
    jsonBody({ question }),
    token,
  )
}

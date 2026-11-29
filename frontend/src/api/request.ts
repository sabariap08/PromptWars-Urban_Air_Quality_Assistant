const API_BASE =
  (import.meta.env.VITE_API_BASE_URL as string | undefined) ??
  (import.meta.env.VITE_API_URL as string | undefined) ??
  '/api/v1'
const REQUEST_TIMEOUT_MS = 45_000

/**
 * Error raised for failed API calls, retaining the backend code and status when available.
 * Network and timeout failures use status 0 with NETWORK_ERROR or REQUEST_TIMEOUT.
 */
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

function buildHeaders(options: RequestInit, token?: string | null): Headers {
  const headers = new Headers(options.headers)
  if (options.body) headers.set('Content-Type', 'application/json')
  if (token) headers.set('Authorization', `Bearer ${token}`)
  return headers
}

function linkSignal(
  source: AbortSignal | null | undefined,
  controller: AbortController,
): () => void {
  const onAbort = () => controller.abort()
  if (!source) return onAbort
  if (source.aborted) controller.abort()
  else source.addEventListener('abort', onAbort, { once: true })
  return onAbort
}

function responseError(status: number, payload: unknown): ApiError {
  const envelope = (payload ?? {}) as {
    error?: { code?: string; message?: string }
    details?: unknown
  }
  return new ApiError(
    status,
    envelope.error?.code ?? 'REQUEST_FAILED',
    envelope.error?.message ?? 'The request could not be completed.',
    envelope.details,
  )
}

/**
 * Performs a JSON request against the configured API base URL.
 * @param path - Path appended to VITE_API_BASE_URL, VITE_API_URL, or `/api/v1`.
 * @param options - Fetch options; a body automatically sets JSON content type.
 * @param token - Optional bearer token sent only when provided.
 * @param timeoutMs - Abort deadline in milliseconds.
 * @returns The parsed JSON payload cast to the expected response type.
 * @throws {ApiError} On timeout, network failure, or a non-2xx response with an error envelope.
 */
export async function request<T>(
  path: string,
  options: RequestInit = {},
  token?: string | null,
  timeoutMs = REQUEST_TIMEOUT_MS,
): Promise<T> {
  const headers = buildHeaders(options, token)
  const controller = new AbortController()
  const timeout = setTimeout(() => controller.abort(), timeoutMs)
  const onAbort = linkSignal(options.signal, controller)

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
  if (!response.ok) throw responseError(response.status, payload)
  return payload as T
}

/** Creates a POST request options object with a JSON body. */
export function jsonBody(value: unknown): RequestInit {
  return { method: 'POST', body: JSON.stringify(value) }
}

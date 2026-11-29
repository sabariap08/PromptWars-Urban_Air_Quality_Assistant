import { afterEach, describe, expect, it, vi } from 'vitest'
import { createPlan, getStatus, parseProfile } from './client'

afterEach(() => {
  vi.unstubAllGlobals()
  vi.unstubAllEnvs()
  vi.resetModules()
  vi.useRealTimers()
})

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

describe('api client', () => {
  it('sends the one-time bearer token only for private requests', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ id: 'plan-1' }))
    vi.stubGlobal('fetch', fetchMock)

    await createPlan('h-1', 'secret-token', 'short')

    expect(fetchMock).toHaveBeenCalledTimes(1)
    const [url, options] = fetchMock.mock.calls[0] as [string, RequestInit]
    expect(url).toBe('/api/v1/households/h-1/plan')
    expect(new Headers(options.headers).get('Authorization')).toBe('Bearer secret-token')
    expect(JSON.parse(String(options.body))).toEqual({ user_note: 'short' })
  })

  it('posts free-text answers to the public profile parser', async () => {
    const body = {
      members: 'm1 adult',
      routines: 'none',
      housing: 'ventilation=often',
      location: 'Delhi | 28.65, 77.23',
    }
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ mode: 'parsed', profile: {} }))
    vi.stubGlobal('fetch', fetchMock)

    await parseProfile(body)

    expect(fetchMock).toHaveBeenCalledTimes(1)
    const [url, options] = fetchMock.mock.calls[0] as [string, RequestInit]
    expect(url).toBe('/api/v1/profile/parse')
    expect(new Headers(options.headers).get('Authorization')).toBeNull()
    expect(JSON.parse(String(options.body))).toEqual(body)
  })

  it('prefers VITE_API_BASE_URL over the legacy API URL variable', async () => {
    vi.stubEnv('VITE_API_BASE_URL', 'https://api.example/api/v1')
    vi.resetModules()
    const { getStatus: getStatusFromEnv } = await import('./client')
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ status: 'ok' }))
    vi.stubGlobal('fetch', fetchMock)

    await getStatusFromEnv()

    expect(fetchMock).toHaveBeenCalledTimes(1)
    expect(fetchMock.mock.calls[0]?.[0]).toBe('https://api.example/api/v1/status')
  })

  it('preserves the backend error code in a typed error', async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue(
        jsonResponse({ error: { code: 'NO_PLAN', message: 'Generate a plan first' } }, 409),
      )
    vi.stubGlobal('fetch', fetchMock)

    await expect(getStatus()).rejects.toMatchObject({
      name: 'ApiError',
      status: 409,
      code: 'NO_PLAN',
    })
  })

  it('maps abort/timeout failures to a friendly timeout error', async () => {
    vi.useFakeTimers()
    const fetchMock = vi.fn((_url: string, options?: RequestInit) => {
      const signal = options?.signal
      return new Promise<Response>((_resolve, reject) => {
        signal?.addEventListener('abort', () => {
          reject(new DOMException('Aborted', 'AbortError'))
        })
      })
    })
    vi.stubGlobal('fetch', fetchMock)

    let settled = false
    const pending = getStatus().catch((error: unknown) => {
      settled = true
      throw error
    })
    await vi.advanceTimersByTimeAsync(31_000)
    expect(settled).toBe(false)
    const assertion = expect(pending).rejects.toMatchObject({
      name: 'ApiError',
      code: 'REQUEST_TIMEOUT',
    })
    await vi.advanceTimersByTimeAsync(14_000)
    await assertion
    expect(fetchMock).toHaveBeenCalledTimes(1)
  })

  it('gives plan creation a deadline above the backend plan budget', async () => {
    vi.useFakeTimers()
    const fetchMock = vi.fn((_url: string, options?: RequestInit) => {
      const signal = options?.signal
      return new Promise<Response>((_resolve, reject) => {
        signal?.addEventListener('abort', () => {
          reject(new DOMException('Aborted', 'AbortError'))
        })
      })
    })
    vi.stubGlobal('fetch', fetchMock)

    let settled = false
    const pending = createPlan('h-1', 'secret-token').catch((error: unknown) => {
      settled = true
      throw error
    })
    await vi.advanceTimersByTimeAsync(31_000)
    expect(settled).toBe(false)
    const assertion = expect(pending).rejects.toMatchObject({
      name: 'ApiError',
      code: 'REQUEST_TIMEOUT',
    })
    await vi.advanceTimersByTimeAsync(14_000)
    await assertion
    expect(fetchMock).toHaveBeenCalledTimes(1)
  })
})

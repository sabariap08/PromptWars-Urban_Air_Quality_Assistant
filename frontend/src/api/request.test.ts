import { afterEach, describe, expect, it, vi } from 'vitest'
import { household } from '../test/fixtures'
import { getStatus } from './client'
import { request } from './request'

afterEach(() => {
  vi.unstubAllGlobals()
  vi.useRealTimers()
})

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

describe('api request helpers', () => {
  it('routes typed endpoint helpers with scoped bearer tokens', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ ok: true }))
    vi.stubGlobal('fetch', fetchMock)
    const { location, members, routines, housing, community_code } = household
    const { ask, communitySummary, createHousehold, pledge, searchLocations, simulate } =
      await import('./client')

    await searchLocations('Delhi')
    await createHousehold({ location, members, routines, housing, community_code })
    await simulate('h-1', 'secret-token', {
      routine_id: 'r1',
      option_a: 'car',
      option_b: 'metro',
      distance_km: 5,
    })
    await pledge('h-1', 'secret-token', {
      community_code: 'Green4U',
      action_id: 'IN-VENT-001',
    })
    await communitySummary('Green4U')
    await ask('h-1', 'secret-token', 'Why?')

    expect(fetchMock.mock.calls.map(([url]) => url)).toEqual([
      '/api/v1/locations/search?q=Delhi',
      '/api/v1/households',
      '/api/v1/households/h-1/simulate',
      '/api/v1/households/h-1/pledges',
      '/api/v1/community/Green4U/summary',
      '/api/v1/households/h-1/ask',
    ])
    expect(
      fetchMock.mock.calls.map(([, options]) =>
        new Headers((options as RequestInit).headers).get('Authorization'),
      ),
    ).toEqual([
      null,
      null,
      'Bearer secret-token',
      'Bearer secret-token',
      null,
      'Bearer secret-token',
    ])
  })

  it('maps network failures to a network error', async () => {
    const fetchMock = vi.fn().mockRejectedValue(new TypeError('offline'))
    vi.stubGlobal('fetch', fetchMock)

    await expect(getStatus()).rejects.toMatchObject({ status: 0, code: 'NETWORK_ERROR' })
  })

  it('links caller abort signals to the internal timeout controller', async () => {
    const fetchMock = vi.fn(
      (_url: string, options?: RequestInit) =>
        new Promise<Response>((_resolve, reject) => {
          options?.signal?.addEventListener('abort', () => {
            reject(new DOMException('Aborted', 'AbortError'))
          })
        }),
    )
    vi.stubGlobal('fetch', fetchMock)
    const controller = new AbortController()
    const pending = request('/status', { signal: controller.signal })

    controller.abort()

    await expect(pending).rejects.toMatchObject({ status: 0, code: 'REQUEST_TIMEOUT' })
  })

  it('accepts an already-aborted caller signal', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ status: 'ok' }))
    vi.stubGlobal('fetch', fetchMock)
    const controller = new AbortController()
    controller.abort()

    await expect(request('/status', { signal: controller.signal })).resolves.toEqual({
      status: 'ok',
    })
    expect(fetchMock).toHaveBeenCalledTimes(1)
  })

  it('uses default error details when the response has no error envelope', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({}, 500))
    vi.stubGlobal('fetch', fetchMock)

    await expect(getStatus()).rejects.toMatchObject({
      status: 500,
      code: 'REQUEST_FAILED',
      message: 'The request could not be completed.',
    })
  })

  it('handles non-json error responses', async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response('not json', { status: 503 }))
    vi.stubGlobal('fetch', fetchMock)

    await expect(getStatus()).rejects.toMatchObject({ status: 503, code: 'REQUEST_FAILED' })
  })
})

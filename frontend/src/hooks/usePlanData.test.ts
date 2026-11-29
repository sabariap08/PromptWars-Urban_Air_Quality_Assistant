import { act, renderHook } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { usePlanData } from './usePlanData'
import { forecast, household, plan } from '../test/fixtures'

const { loadMock } = vi.hoisted(() => ({ loadMock: vi.fn() }))

vi.mock('../features/plan/loadPlanBundle', () => ({ loadPlanBundle: loadMock }))

describe('usePlanData', () => {
  beforeEach(() => {
    loadMock.mockReset()
  })

  it('retries failed loads and dedupes only successful loads', async () => {
    loadMock
      .mockRejectedValueOnce(new Error('offline'))
      .mockResolvedValue({ household, forecast, plan })
    const { result } = renderHook(() => usePlanData())

    await act(async () => {
      await result.current.loadFor('h1', 't1')
    })
    expect(result.current.error).toBe('Could not load this household.')
    expect(result.current.household).toBeNull()

    await act(async () => {
      await result.current.loadFor('h1', 't1')
    })
    expect(loadMock).toHaveBeenCalledTimes(2)
    expect(result.current.error).toBe('')
    expect(result.current.household).toEqual(household)

    await act(async () => {
      await Promise.all([result.current.loadFor('h1', 't1'), result.current.loadFor('h1', 't1')])
    })
    expect(loadMock).toHaveBeenCalledTimes(2)
  })
})

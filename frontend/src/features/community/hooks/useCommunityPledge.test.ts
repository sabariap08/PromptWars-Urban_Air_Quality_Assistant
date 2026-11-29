import { act, renderHook, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { ApiError, communitySummary, pledge } from '../../../api/client'
import { useCommunityPledge } from './useCommunityPledge'

vi.mock('../../../api/client', () => ({
  ApiError: class ApiError extends Error {
    constructor(_status: number, _code: string, message: string) {
      super(message)
    }
  },
  communitySummary: vi.fn(),
  pledge: vi.fn(),
}))

const summary = {
  action_counts: { 'IN-VENT-001': 5 },
  message: '',
  threshold: 3,
  visible: true,
}

describe('useCommunityPledge', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(communitySummary).mockResolvedValue(summary)
    vi.mocked(pledge).mockResolvedValue({ recorded: true, summary })
  })

  it('defers summary loading until the panel is active', async () => {
    const { result, rerender } = renderHook(
      ({ active }) => useCommunityPledge('h1', 't1', 'Green4U', active),
      { initialProps: { active: false } },
    )
    expect(communitySummary).not.toHaveBeenCalled()

    rerender({ active: true })
    await waitFor(() => expect(result.current.summary).toEqual(summary))
    expect(communitySummary).toHaveBeenCalledWith('Green4U')

    rerender({ active: false })
    rerender({ active: true })
    expect(communitySummary).toHaveBeenCalledTimes(1)
  })

  it('ignores invalid community codes', () => {
    renderHook(() => useCommunityPledge('h1', 't1', 'bad code!', true))
    expect(communitySummary).not.toHaveBeenCalled()
  })

  it('submits a pledge and reports the server message', async () => {
    const { result } = renderHook(() => useCommunityPledge('h1', 't1', 'Green4U', true))
    await waitFor(() => expect(result.current.summary).toEqual(summary))

    await act(async () => {
      await result.current.submit()
    })

    expect(pledge).toHaveBeenCalledWith('h1', 't1', {
      community_code: 'Green4U',
      action_id: 'IN-VENT-001',
    })
    expect(result.current.message).toMatch(/anonymous count/)
  })

  it('surfaces failed pledge submissions', async () => {
    vi.mocked(pledge).mockRejectedValueOnce(new ApiError(503, 'SERVICE_UNAVAILABLE', 'down'))
    const { result } = renderHook(() => useCommunityPledge('h1', 't1', 'Green4U', true))
    await waitFor(() => expect(result.current.summary).toEqual(summary))

    await act(async () => {
      await result.current.submit()
    })

    expect(result.current.error).toBe('down')
  })
})

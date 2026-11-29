import { act, renderHook } from '@testing-library/react'
import { beforeEach, describe, expect, it } from 'vitest'
import { setActiveSession, useSession } from './useSession'

describe('useSession', () => {
  beforeEach(() => {
    setActiveSession(null)
    window.sessionStorage.clear()
  })

  it('holds the household token only in memory', () => {
    const { result } = renderHook(() => useSession())

    act(() => result.current.save({ id: 'h1', token: 't1' }))

    expect(result.current.session).toEqual({ id: 'h1', token: 't1' })
    expect(window.sessionStorage.getItem('uaa.household')).toBeNull()
    expect(window.sessionStorage.getItem('uaa.token')).toBeNull()
  })

  it('clears the in-memory session', () => {
    const { result } = renderHook(() => useSession())

    act(() => result.current.save({ id: 'h1', token: 't1' }))
    act(() => result.current.clear())

    expect(result.current.session).toBeNull()
  })
})

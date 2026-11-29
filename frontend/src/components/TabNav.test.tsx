import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { TabNav } from './TabNav'

describe('TabNav', () => {
  it('jumps to the first and last tabs with Home and End', async () => {
    const onSelect = vi.fn()
    render(<TabNav tab="plan" onSelect={onSelect} />)
    const first = screen.getByRole('tab', { name: 'Today' })
    first.focus()

    await userEvent.keyboard('{End}')
    expect(onSelect).toHaveBeenLastCalledWith('assistant')
    expect(screen.getByRole('tab', { name: 'Assistant' })).toHaveFocus()

    await userEvent.keyboard('{Home}')
    expect(onSelect).toHaveBeenLastCalledWith('plan')
    expect(first).toHaveFocus()
  })

  it('wraps arrow-key navigation', async () => {
    const onSelect = vi.fn()
    render(<TabNav tab="assistant" onSelect={onSelect} />)
    screen.getByRole('tab', { name: 'Assistant' }).focus()

    await userEvent.keyboard('{ArrowRight}')
    expect(onSelect).toHaveBeenLastCalledWith('plan')
    expect(screen.getByRole('tab', { name: 'Today' })).toHaveFocus()

    await userEvent.keyboard('{ArrowLeft}')
    expect(onSelect).toHaveBeenLastCalledWith('assistant')
    expect(screen.getByRole('tab', { name: 'Assistant' })).toHaveFocus()
  })
})

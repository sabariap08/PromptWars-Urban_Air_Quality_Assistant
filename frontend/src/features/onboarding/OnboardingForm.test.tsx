import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { axe } from 'vitest-axe'
import { OnboardingForm } from './OnboardingForm'

vi.mock('../../api/client', () => ({
  ApiError: class ApiError extends Error {},
  createHousehold: vi.fn(),
  searchLocations: vi.fn().mockResolvedValue([]),
}))

describe('OnboardingForm', () => {
  it('has labels and fieldset grouping', () => {
    render(<OnboardingForm existing={null} onCreated={vi.fn()} />)
    expect(screen.getByLabelText(/^Place$/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/Latitude/i)).toBeInTheDocument()
    expect(screen.getByRole('group', { name: /Members/i })).toBeInTheDocument()
    expect(screen.getByRole('group', { name: /Ventilation and fuels/i })).toBeInTheDocument()
  })

  it('shows associated validation error', async () => {
    render(<OnboardingForm existing={null} onCreated={vi.fn()} />)
    await userEvent.clear(screen.getByLabelText(/^Place$/i))
    await userEvent.click(screen.getByRole('button', { name: /Save household/i }))
    expect(screen.getAllByText(/Enter a place name and valid coordinates/i).length).toBeGreaterThan(
      0,
    )
    expect(screen.getByLabelText(/^Place$/i)).toHaveAttribute('aria-invalid', 'true')
    expect(screen.getByRole('alert')).toHaveFocus()
  })

  it('has no basic axe violations', async () => {
    const { container } = render(<OnboardingForm existing={null} onCreated={vi.fn()} />)
    const results = await axe(container, { rules: { 'color-contrast': { enabled: false } } })
    expect(results.violations).toEqual([])
  })
})

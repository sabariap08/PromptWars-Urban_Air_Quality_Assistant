import { render, screen, waitFor } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { axe } from 'vitest-axe'
import { IndoorView } from './IndoorView'
import { household } from '../../test/fixtures'

vi.mock('../../api/client', () => ({
  ApiError: class ApiError extends Error {},
  indoorAudit: vi.fn().mockResolvedValue({
    fixes: [
      {
        rule_id: 'IN-1',
        recommendation: 'Open windows',
        score: 1,
        benefit: 'high',
        cost_tier: 'low',
        effort: 'low',
        evidence_level: 'medium',
        source: 'rule',
        caveat: 'none',
      },
    ],
    ventilation: null,
    note: 'Note',
  }),
}))

describe('IndoorView accessibility', () => {
  it('has no basic axe violations', async () => {
    const { container } = render(<IndoorView household={household} />)
    await waitFor(() => expect(screen.getByText(/Open windows/)).toBeInTheDocument())
    const results = await axe(container, { rules: { 'color-contrast': { enabled: false } } })
    expect(results.violations).toEqual([])
  })
})

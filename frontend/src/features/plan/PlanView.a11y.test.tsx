import { render } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { axe } from 'vitest-axe'
import { PlanView } from './PlanView'
import { forecast, household, plan } from '../../test/fixtures'

describe('PlanView accessibility', () => {
  it('has no basic axe violations', async () => {
    const { container } = render(
      <PlanView plan={plan} forecast={forecast} household={household} onWhy={vi.fn()} />,
    )
    const results = await axe(container, { rules: { 'color-contrast': { enabled: false } } })
    expect(results.violations).toEqual([])
  })
})

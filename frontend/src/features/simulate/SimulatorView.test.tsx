import { fireEvent, render, screen } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { ApiError, simulate } from '../../api/client'
import type { RoutineInput, Simulation } from '../../types/api'
import { SimulatorView } from './SimulatorView'

vi.mock('../../api/client', () => ({
  ApiError: class ApiError extends Error {
    constructor(_status: number, _code: string, message: string) {
      super(message)
    }
  },
  simulate: vi.fn(),
}))

const routines: RoutineInput[] = [
  {
    id: 'r1',
    member_id: 'adult-1',
    activity: 'work_commute',
    duration_min: 45,
    usual_start: '09:00',
    window_start: '07:00',
    window_end: '11:00',
    mode: 'car',
    distance_km: 6,
    flexible: true,
  },
  {
    id: 'r2',
    member_id: 'adult-1',
    activity: 'exercise',
    duration_min: 30,
    usual_start: '18:00',
    window_start: '16:00',
    window_end: '20:00',
    mode: 'walk',
    distance_km: 3,
    flexible: true,
  },
]

const simulation: Simulation = {
  household_id: 'h1',
  routine_id: 'r2',
  modes: [
    {
      mode: 'car',
      rank: 1,
      note: 'Indicative ranges, not a safety rating.',
      time_min: 30,
      exposure: { low: 1, high: 2 },
      co2e_g: { low: 0, high: 10 },
    },
  ],
  assumptions: ['Assumed 6 km'],
  limitations: ['Not a safety rating'],
  difference: {},
  timezone: 'Asia/Kolkata',
  timezone_defaulted: true,
}

function renderView(options: RoutineInput[] = routines) {
  return render(<SimulatorView householdId="h1" token="t1" routines={options} />)
}

describe('SimulatorView', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(simulate).mockResolvedValue(simulation)
  })

  it('requires a routine before calling the API', async () => {
    renderView([])

    fireEvent.click(screen.getByRole('button', { name: 'Compare options' }))

    expect(await screen.findByText('Choose a routine and two different modes.')).toBeInTheDocument()
    expect(simulate).not.toHaveBeenCalled()
  })

  it('requires two different modes', async () => {
    renderView()

    fireEvent.change(screen.getByLabelText('Option B'), { target: { value: 'car' } })
    fireEvent.click(screen.getByRole('button', { name: 'Compare options' }))

    expect(await screen.findByText('Choose a routine and two different modes.')).toBeInTheDocument()
    expect(simulate).not.toHaveBeenCalled()
  })

  it('submits chosen values and renders backend-computed ranges', async () => {
    renderView()

    fireEvent.change(screen.getByLabelText('Routine'), { target: { value: 'r2' } })
    fireEvent.change(screen.getByLabelText('Option B'), { target: { value: 'cycle' } })
    fireEvent.change(screen.getByLabelText('Distance (km)'), { target: { value: '8' } })
    fireEvent.click(screen.getByRole('button', { name: 'Compare options' }))

    expect(await screen.findByText('Comparison')).toBeInTheDocument()
    expect(screen.getByText('1. Car')).toBeInTheDocument()
    expect(screen.getByText('Assumed 6 km')).toBeInTheDocument()
    expect(screen.getByText('Not a safety rating')).toBeInTheDocument()
    expect(simulate).toHaveBeenCalledWith('h1', 't1', {
      routine_id: 'r2',
      option_a: 'car',
      option_b: 'cycle',
      distance_km: 8,
    })
  })

  it('shows backend and generic simulation failures', async () => {
    vi.mocked(simulate).mockRejectedValueOnce(new ApiError(422, 'BAD_REQUEST', 'Cannot compare'))
    const { unmount } = renderView()

    fireEvent.click(screen.getByRole('button', { name: 'Compare options' }))
    expect(await screen.findByText('Cannot compare')).toBeInTheDocument()
    unmount()

    vi.mocked(simulate).mockRejectedValueOnce(new Error('offline'))
    renderView()
    fireEvent.click(screen.getByRole('button', { name: 'Compare options' }))
    expect(await screen.findByText('Simulation failed.')).toBeInTheDocument()
  })

  it('disables the button while a comparison is pending', async () => {
    let resolveSimulation: (value: Simulation) => void = () => undefined
    vi.mocked(simulate).mockReturnValue(
      new Promise<Simulation>((resolve) => {
        resolveSimulation = resolve
      }),
    )
    renderView()

    fireEvent.click(screen.getByRole('button', { name: 'Compare options' }))

    expect(screen.getByRole('button', { name: 'Comparing...' })).toBeDisabled()
    resolveSimulation(simulation)
    expect(await screen.findByText('Comparison')).toBeInTheDocument()
  })
})

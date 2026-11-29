import { fireEvent, render, screen } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { ApiError, ask } from '../../api/client'
import type { AskAnswer } from '../../types/api'
import { AssistantView } from './AssistantView'

vi.mock('../../api/client', () => ({
  ApiError: class ApiError extends Error {
    constructor(_status: number, _code: string, message: string) {
      super(message)
    }
  },
  ask: vi.fn(),
}))

const answer: AskAnswer = {
  answer: 'Because the commute moved to cleaner hours.',
  evidence_ids: ['PLAN-SHIFT-SHIFT'],
  mode: 'fallback',
  needs_clarification: false,
}

function renderView(question = 'Why was this moved?') {
  const onQuestionChange = vi.fn()
  const view = render(
    <AssistantView
      householdId="h1"
      token="t1"
      question={question}
      onQuestionChange={onQuestionChange}
    />,
  )
  return { ...view, onQuestionChange }
}

describe('AssistantView', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('rejects an empty question before calling the API', async () => {
    renderView('   ')

    fireEvent.click(screen.getByRole('button', { name: 'Ask' }))

    expect(await screen.findByText('Ask a question first.')).toBeInTheDocument()
    expect(ask).not.toHaveBeenCalled()
  })

  it('renders a grounded answer with evidence and clears it when the question changes', async () => {
    vi.mocked(ask).mockResolvedValue(answer)
    const { rerender } = renderView()

    fireEvent.change(screen.getByLabelText('Question'), { target: { value: 'Why?' } })
    fireEvent.click(screen.getByRole('button', { name: 'Ask' }))

    expect(await screen.findByText(answer.answer)).toBeInTheDocument()
    expect(screen.getByText('Evidence: PLAN-SHIFT-SHIFT')).toBeInTheDocument()
    expect(screen.getByText('fallback')).toBeInTheDocument()
    expect(ask).toHaveBeenCalledWith('h1', 't1', 'Why was this moved?')

    rerender(
      <AssistantView
        householdId="h1"
        token="t1"
        question="What changed?"
        onQuestionChange={vi.fn()}
      />,
    )
    expect(screen.queryByText(answer.answer)).not.toBeInTheDocument()
  })

  it('shows the clarification prompt when the answer needs it', async () => {
    vi.mocked(ask).mockResolvedValue({
      answer: 'Please clarify',
      evidence_ids: [],
      mode: 'fallback',
      needs_clarification: true,
    })
    renderView()

    fireEvent.click(screen.getByRole('button', { name: 'Ask' }))

    expect(await screen.findByText('Please clarify')).toBeInTheDocument()
    expect(screen.getByText('The assistant needs a more specific question.')).toBeInTheDocument()
  })

  it('shows backend and generic failures inline', async () => {
    vi.mocked(ask).mockRejectedValueOnce(new ApiError(429, 'RATE_LIMITED', 'Too many questions'))
    const { unmount } = renderView()

    fireEvent.click(screen.getByRole('button', { name: 'Ask' }))
    expect(await screen.findByText('Too many questions')).toBeInTheDocument()
    unmount()

    vi.mocked(ask).mockRejectedValueOnce(new Error('offline'))
    renderView()
    fireEvent.click(screen.getByRole('button', { name: 'Ask' }))
    expect(await screen.findByText('The assistant is unavailable.')).toBeInTheDocument()
  })

  it('disables the button while an answer is pending', async () => {
    let resolveAnswer: (value: AskAnswer) => void = () => undefined
    vi.mocked(ask).mockReturnValue(
      new Promise<AskAnswer>((resolve) => {
        resolveAnswer = resolve
      }),
    )
    renderView()

    fireEvent.click(screen.getByRole('button', { name: 'Ask' }))

    expect(screen.getByRole('button', { name: 'Checking...' })).toBeDisabled()
    resolveAnswer(answer)
    expect(await screen.findByText(answer.answer)).toBeInTheDocument()
  })
})

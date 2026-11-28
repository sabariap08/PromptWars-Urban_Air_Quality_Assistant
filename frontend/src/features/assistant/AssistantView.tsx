import { useEffect, useState } from 'react'
import { ApiError, ask } from '../../api/client'
import type { AskAnswer } from '../../types/api'

type Props = {
  householdId: string
  token: string
  question: string
  onQuestionChange: (question: string) => void
}

function QuestionForm({
  question,
  onQuestionChange,
  error,
  busy,
  onSubmit,
}: {
  question: string
  onQuestionChange: (question: string) => void
  error: string
  busy: boolean
  onSubmit: () => void
}) {
  return (
    <section className="card">
      <h2>Ask about this plan</h2>
      <p className="muted">
        Answers are checked against the plan. Medical questions are refused and the assistant never
        invents readings.
      </p>
      <label>
        Question
        <textarea
          rows={4}
          value={question}
          onChange={(event) => onQuestionChange(event.target.value)}
          placeholder="Why was this routine moved?"
        />
      </label>
      {error ? <p className="error">{error}</p> : null}
      <button type="button" onClick={onSubmit} disabled={busy}>
        {busy ? 'Checking...' : 'Ask'}
      </button>
    </section>
  )
}

function AnswerCard({ answer }: { answer: AskAnswer | null }) {
  if (!answer) return null
  return (
    <section className="card">
      <div className="row row--between">
        <h2>Answer</h2>
        <span className={`pill pill--${answer.mode}`}>{answer.mode}</span>
      </div>
      <p>{answer.answer}</p>
      {answer.evidence_ids.length ? (
        <p className="muted">Evidence: {answer.evidence_ids.join(', ')}</p>
      ) : null}
      {answer.needs_clarification ? (
        <p className="muted">The assistant needs a more specific question.</p>
      ) : null}
    </section>
  )
}

/**
 * Presents a bounded question-and-answer view for the current plan.
 * @param householdId - Household identifier for assistant calls.
 * @param token - Access token for private calls.
 * @param question - Shared question text controlled by the parent.
 * @param onQuestionChange - Callback updating the question.
 * @returns A form and optional answer card; API failures are shown inline.
 */
export function AssistantView({ householdId, token, question, onQuestionChange }: Props) {
  const [answer, setAnswer] = useState<AskAnswer | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (question) setAnswer(null)
  }, [question])

  async function submit() {
    if (!question.trim()) {
      setError('Ask a question first.')
      return
    }
    setBusy(true)
    setError('')
    try {
      setAnswer(await ask(householdId, token, question.trim()))
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'The assistant is unavailable.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="stack">
      <QuestionForm
        question={question}
        onQuestionChange={onQuestionChange}
        error={error}
        busy={busy}
        onSubmit={submit}
      />
      <AnswerCard answer={answer} />
    </div>
  )
}

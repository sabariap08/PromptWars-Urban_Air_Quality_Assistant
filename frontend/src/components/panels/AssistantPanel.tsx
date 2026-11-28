import { AssistantView } from '../../features/assistant/AssistantView'
import type { SavedSession } from '../../hooks/useSession'
import type { Tab } from '../../types/navigation'

type Props = {
  tab: Tab
  session: SavedSession | null
  question: string
  onQuestionChange: (question: string) => void
}

/**
 * Hosts the bounded assistant tab panel.
 * @param tab - Active tab id used to hide this panel.
 * @param session - Saved household credentials for assistant calls.
 * @param question - Shared question text, pre-filled by recommendation "why" actions.
 * @param onQuestionChange - Callback updating the shared question.
 * @returns A labelled tabpanel, empty when no session is available.
 */
export function AssistantPanel({ tab, session, question, onQuestionChange }: Props) {
  return (
    <section
      id="panel-assistant"
      role="tabpanel"
      aria-labelledby="tab-assistant"
      hidden={tab !== 'assistant'}
    >
      {session ? (
        <AssistantView
          householdId={session.id}
          token={session.token}
          question={question}
          onQuestionChange={onQuestionChange}
        />
      ) : null}
    </section>
  )
}

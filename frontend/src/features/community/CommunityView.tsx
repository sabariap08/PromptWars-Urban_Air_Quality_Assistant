import { AggregateCard } from './components/AggregateCard'
import { PledgeForm } from './components/PledgeForm'
import { useCommunityPledge } from './hooks/useCommunityPledge'

type Props = {
  householdId: string
  token: string
  householdCode: string | null
}

/**
 * Manages anonymous community pledges and their privacy-thresholded summary.
 * @param householdId - Household identifier for pledge calls.
 * @param token - Access token for private calls.
 * @param householdCode - Initial community code for the household.
 * @returns A pledge form and optional aggregate card; API failures are shown inline.
 */
export function CommunityView({ householdId, token, householdCode }: Props) {
  const { code, setCode, action, setAction, summary, message, error, busy, submit } =
    useCommunityPledge(householdId, token, householdCode)
  return (
    <div className="stack">
      <PledgeForm
        code={code}
        action={action}
        onCode={setCode}
        onAction={setAction}
        onSubmit={submit}
        error={error}
        message={message}
        busy={busy}
        canSubmit={summary !== null}
      />
      {summary ? <AggregateCard summary={summary} /> : null}
    </div>
  )
}

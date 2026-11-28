import type { MemberInput } from '../../../types/api'
import { MemberRow } from './MemberRow'

type Props = {
  members: MemberInput[]
  onChange: (members: MemberInput[]) => void
  invalid: boolean
  errorId: string
}

/**
 * Edits household members with validation-linked inputs.
 * @param members - Current member list.
 * @param onChange - Callback receiving the updated list.
 * @param invalid - Whether the shared error applies to these fields.
 * @param errorId - Id of the shared error element.
 * @returns A member editor section; no failure modes.
 */
export function MemberEditor({ members, onChange, invalid, errorId }: Props) {
  function update(index: number, patch: Partial<MemberInput>) {
    onChange(members.map((item, i) => (i === index ? { ...item, ...patch } : item)))
  }
  return (
    <section className="card" aria-labelledby="members-heading">
      <div className="row row--between">
        <h2 id="members-heading">Household members</h2>
        <button
          type="button"
          onClick={() =>
            onChange([
              ...members,
              { id: `member-${members.length + 1}`, age_band: 'adult', sensitive: false },
            ])
          }
          disabled={members.length >= 4}
        >
          Add member
        </button>
      </div>
      <fieldset>
        <legend>Members (1 to 4)</legend>
        {members.map((member, index) => (
          <MemberRow
            key={index}
            member={member}
            index={index}
            invalid={invalid}
            errorId={errorId}
            onUpdate={(patch) => update(index, patch)}
          />
        ))}
      </fieldset>
    </section>
  )
}

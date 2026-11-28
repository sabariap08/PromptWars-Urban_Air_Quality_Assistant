import type { AgeBand, MemberInput } from '../../../types/api'

const AGE_BANDS: AgeBand[] = ['child', 'teen', 'adult', 'elderly']

type Props = {
  member: MemberInput
  index: number
  invalid: boolean
  errorId: string
  onUpdate: (patch: Partial<MemberInput>) => void
}

/**
 * Renders one household member row.
 * @param member - Current member values.
 * @param index - Row index used for stable input ids.
 * @param invalid - Whether the shared error applies to these fields.
 * @param errorId - Id of the shared error element.
 * @param onUpdate - Callback receiving a partial member patch.
 * @returns A labelled member row; no failure modes.
 */
export function MemberRow({ member, index, invalid, errorId, onUpdate }: Props) {
  return (
    <div className="grid grid--3">
      <label htmlFor={`member-id-${index}`}>
        Short name
        <input
          id={`member-id-${index}`}
          value={member.id}
          onChange={(event) => onUpdate({ id: event.target.value })}
          aria-invalid={invalid}
          aria-describedby={invalid ? errorId : undefined}
        />
      </label>
      <label htmlFor={`member-age-${index}`}>
        Age band
        <select
          id={`member-age-${index}`}
          value={member.age_band}
          onChange={(event) => onUpdate({ age_band: event.target.value as AgeBand })}
        >
          {AGE_BANDS.map((band) => (
            <option key={band} value={band}>
              {band}
            </option>
          ))}
        </select>
      </label>
      <label className="checkbox" htmlFor={`member-sensitive-${index}`}>
        <input
          id={`member-sensitive-${index}`}
          type="checkbox"
          checked={member.sensitive}
          onChange={(event) => onUpdate({ sensitive: event.target.checked })}
        />
        Additional sensitivity
      </label>
    </div>
  )
}

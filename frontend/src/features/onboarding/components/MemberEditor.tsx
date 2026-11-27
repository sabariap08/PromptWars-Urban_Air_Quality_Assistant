import type { AgeBand, MemberInput } from '../../../types/api'

const AGE_BANDS: AgeBand[] = ['child', 'teen', 'adult', 'elderly']

type Props = {
  members: MemberInput[]
  onChange: (members: MemberInput[]) => void
  invalid: boolean
  errorId: string
}

export function MemberEditor({ members, onChange, invalid, errorId }: Props) {
  function update(index: number, patch: Partial<MemberInput>) {
    onChange(members.map((item, i) => (i === index ? { ...item, ...patch } : item)))
  }
  return (
    <section className="card" aria-labelledby="members-heading">
      <div className="row row--between">
        <h2 id="members-heading">Household members</h2>
        <button type="button" onClick={() => onChange([...members, { id: `member-${members.length + 1}`, age_band: 'adult', sensitive: false }])} disabled={members.length >= 4}>
          Add member
        </button>
      </div>
      <fieldset>
        <legend>Members (1 to 4)</legend>
        {members.map((member, index) => (
          <div className="grid grid--3" key={index}>
            <label htmlFor={`member-id-${index}`}>
              Short name
              <input id={`member-id-${index}`} value={member.id} onChange={(e) => update(index, { id: e.target.value })} aria-invalid={invalid} aria-describedby={invalid ? errorId : undefined} />
            </label>
            <label htmlFor={`member-age-${index}`}>
              Age band
              <select id={`member-age-${index}`} value={member.age_band} onChange={(e) => update(index, { age_band: e.target.value as AgeBand })}>
                {AGE_BANDS.map((band) => <option key={band} value={band}>{band}</option>)}
              </select>
            </label>
            <label className="checkbox" htmlFor={`member-sensitive-${index}`}>
              <input id={`member-sensitive-${index}`} type="checkbox" checked={member.sensitive} onChange={(e) => update(index, { sensitive: e.target.checked })} />
              Additional sensitivity
            </label>
          </div>
        ))}
      </fieldset>
    </section>
  )
}

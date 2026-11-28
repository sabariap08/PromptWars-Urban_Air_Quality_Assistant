type Props = {
  query: string
  searching: boolean
  onQuery: (value: string) => void
  onFind: () => void
}

/**
 * Renders the accessible place-search input and button.
 * @param query - Current search text.
 * @param searching - Whether a search is in progress.
 * @param onQuery - Callback updating search text.
 * @param onFind - Callback starting the search.
 * @returns A labelled search row; no failure modes.
 */
export function PlaceSearch({ query, searching, onQuery, onFind }: Props) {
  return (
    <div className="row">
      <label htmlFor="location-search" className="sr-only">
        Search place name
      </label>
      <input
        id="location-search"
        placeholder="Search a city"
        value={query}
        onChange={(event) => onQuery(event.target.value)}
      />
      <button type="button" onClick={onFind} disabled={searching}>
        {searching ? 'Searching...' : 'Find place'}
      </button>
    </div>
  )
}

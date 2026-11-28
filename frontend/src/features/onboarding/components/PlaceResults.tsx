import type { LocationResult } from '../../../types/api'

type Props = { results: LocationResult[]; onChoose: (place: LocationResult) => void }

/**
 * Renders clickable backend place-search results.
 * @param results - Places returned by the search endpoint.
 * @param onChoose - Callback selecting a place.
 * @returns An empty fragment when there are no results, otherwise a labelled list.
 */
export function PlaceResults({ results, onChoose }: Props) {
  if (!results.length) return null
  return (
    <ul className="plain-list" aria-label="Search results">
      {results.map((place) => (
        <li key={place.id}>
          <button type="button" className="link-button" onClick={() => onChoose(place)}>
            {place.name}
            {place.admin1 ? `, ${place.admin1}` : ''}
            {place.country ? `, ${place.country}` : ''}
          </button>
        </li>
      ))}
    </ul>
  )
}

import type { LocationResult } from '../../../types/api'
import { LocationInputs } from './LocationInputs'
import { PlaceResults } from './PlaceResults'
import { PlaceSearch } from './PlaceSearch'
import { useLocationSearch } from '../hooks/useLocationSearch'

type Props = {
  displayName: string
  lat: string
  lon: string
  onDisplayName: (value: string) => void
  onLat: (value: string) => void
  onLon: (value: string) => void
  onError: (value: string) => void
  invalid: boolean
  errorId: string
}

/**
 * Collects a location manually or via backend place search.
 * @param displayName - Current place label.
 * @param lat - Current latitude text.
 * @param lon - Current longitude text.
 * @param onDisplayName - Callback updating the place label.
 * @param onLat - Callback updating latitude text.
 * @param onLon - Callback updating longitude text.
 * @param onError - Callback reporting search failures.
 * @param invalid - Whether the shared error applies to these fields.
 * @param errorId - Id of the shared error element.
 * @returns A location section; search failures are passed to `onError`.
 */
export function LocationField({
  displayName,
  lat,
  lon,
  onDisplayName,
  onLat,
  onLon,
  onError,
  invalid,
  errorId,
}: Props) {
  const search = useLocationSearch(onError)
  function choosePlace(place: LocationResult) {
    onDisplayName(place.name)
    onLat(String(place.latitude))
    onLon(String(place.longitude))
    search.clearResults()
  }
  return (
    <section className="card" aria-labelledby="location-heading">
      <h2 id="location-heading">Where should we plan for?</h2>
      <p className="muted">
        Approximate coordinates are enough. Nothing is placed on a public map.
      </p>
      <LocationInputs
        displayName={displayName}
        lat={lat}
        lon={lon}
        onDisplayName={onDisplayName}
        onLat={onLat}
        onLon={onLon}
        invalid={invalid}
        errorId={errorId}
      />
      <PlaceSearch
        query={search.query}
        searching={search.searching}
        onQuery={search.setQuery}
        onFind={search.findPlace}
      />
      <PlaceResults results={search.results} onChoose={choosePlace} />
    </section>
  )
}

import { useState } from 'react'
import { ApiError, searchLocations } from '../../../api/client'
import type { LocationResult } from '../../../types/api'

type Props = {
  displayName: string
  lat: string
  lon: string
  onDisplayName: (v: string) => void
  onLat: (v: string) => void
  onLon: (v: string) => void
  onError: (v: string) => void
  invalid: boolean
  errorId: string
}

export function LocationField({ displayName, lat, lon, onDisplayName, onLat, onLon, onError, invalid, errorId }: Props) {
  const [query, setQuery] = useState('')
  const [results, setResults] = useState<LocationResult[]>([])
  const [searching, setSearching] = useState(false)

  async function findPlace() {
    if (query.trim().length < 2) return
    setSearching(true)
    onError('')
    try {
      setResults(await searchLocations(query.trim()))
    } catch (caught) {
      onError(caught instanceof ApiError ? caught.message : 'Location search failed.')
    } finally {
      setSearching(false)
    }
  }

  function choosePlace(place: LocationResult) {
    onDisplayName(place.name)
    onLat(String(place.latitude))
    onLon(String(place.longitude))
    setResults([])
  }

  return (
    <section className="card" aria-labelledby="location-heading">
      <h2 id="location-heading">Where should we plan for?</h2>
      <p className="muted">Approximate coordinates are enough. Nothing is placed on a public map.</p>
      <div className="grid grid--3">
        <label htmlFor="location-name">
          Place
          <input id="location-name" value={displayName} onChange={(e) => onDisplayName(e.target.value)} aria-invalid={invalid} aria-describedby={invalid ? errorId : undefined} />
        </label>
        <label htmlFor="location-lat">
          Latitude
          <input id="location-lat" value={lat} inputMode="decimal" onChange={(e) => onLat(e.target.value)} aria-invalid={invalid} aria-describedby={invalid ? errorId : undefined} />
        </label>
        <label htmlFor="location-lon">
          Longitude
          <input id="location-lon" value={lon} inputMode="decimal" onChange={(e) => onLon(e.target.value)} aria-invalid={invalid} aria-describedby={invalid ? errorId : undefined} />
        </label>
      </div>
      <div className="row">
        <label htmlFor="location-search" className="sr-only">Search place name</label>
        <input id="location-search" placeholder="Search a city" value={query} onChange={(e) => setQuery(e.target.value)} />
        <button type="button" onClick={findPlace} disabled={searching}>{searching ? 'Searching...' : 'Find place'}</button>
      </div>
      {results.length ? (
        <ul className="plain-list" aria-label="Search results">
          {results.map((place) => (
            <li key={place.id}>
              <button type="button" className="link-button" onClick={() => choosePlace(place)}>
                {place.name}{place.admin1 ? `, ${place.admin1}` : ''}{place.country ? `, ${place.country}` : ''}
              </button>
            </li>
          ))}
        </ul>
      ) : null}
    </section>
  )
}

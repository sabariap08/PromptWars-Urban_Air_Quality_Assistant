type Props = {
  displayName: string
  lat: string
  lon: string
  onDisplayName: (value: string) => void
  onLat: (value: string) => void
  onLon: (value: string) => void
  invalid: boolean
  errorId: string
}

/**
 * Renders the manual place, latitude and longitude inputs.
 * @param displayName - Current place label.
 * @param lat - Current latitude text.
 * @param lon - Current longitude text.
 * @param onDisplayName - Callback updating the place label.
 * @param onLat - Callback updating latitude text.
 * @param onLon - Callback updating longitude text.
 * @param invalid - Whether the shared error applies to these fields.
 * @param errorId - Id of the shared error element.
 * @returns Three labelled inputs; no failure modes.
 */
export function LocationInputs({
  displayName,
  lat,
  lon,
  onDisplayName,
  onLat,
  onLon,
  invalid,
  errorId,
}: Props) {
  return (
    <div className="grid grid--3">
      <label htmlFor="location-name">
        Place
        <input
          id="location-name"
          value={displayName}
          onChange={(event) => onDisplayName(event.target.value)}
          aria-invalid={invalid}
          aria-describedby={invalid ? errorId : undefined}
        />
      </label>
      <label htmlFor="location-lat">
        Latitude
        <input
          id="location-lat"
          value={lat}
          inputMode="decimal"
          onChange={(event) => onLat(event.target.value)}
          aria-invalid={invalid}
          aria-describedby={invalid ? errorId : undefined}
        />
      </label>
      <label htmlFor="location-lon">
        Longitude
        <input
          id="location-lon"
          value={lon}
          inputMode="decimal"
          onChange={(event) => onLon(event.target.value)}
          aria-invalid={invalid}
          aria-describedby={invalid ? errorId : undefined}
        />
      </label>
    </div>
  )
}

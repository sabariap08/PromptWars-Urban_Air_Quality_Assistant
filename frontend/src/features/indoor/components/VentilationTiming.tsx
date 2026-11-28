import { Card } from '../../../components/Card'
import type { IndoorAudit } from '../../../types/api'
import { formatTime } from '../../../utils/format'

type Props = { ventilation: IndoorAudit['ventilation']; note: string }

/**
 * Shows the modeled ventilation window when the forecast supports one.
 * @param ventilation - Backend ventilation window, or null when unavailable.
 * @param note - Audit note about indoor measurement limits.
 * @returns A card with advice or an unavailable message.
 */
export function VentilationTiming({ ventilation, note }: Props) {
  return (
    <Card title="Ventilation timing">
      {ventilation ? (
        <>
          <p>{ventilation.advice}</p>
          <p className="muted">
            Modeled outdoor PM2.5: {ventilation.mean_pm25} ({ventilation.category_code})
          </p>
          <p className="muted">
            Window: {formatTime(ventilation.start)} to {formatTime(ventilation.end)}
          </p>
        </>
      ) : (
        <p>Not enough reliable hourly data to suggest a window.</p>
      )}
      <p className="muted">{note}</p>
    </Card>
  )
}

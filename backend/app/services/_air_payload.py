"""Private assembly of enriched forecast payloads and stored snapshots."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from app.core.json_types import JsonObject, JsonValue
from app.domain.aqi import compute_cpcb_style_aqi
from app.domain.models import AqiResult, HourPoint, ValidationReport
from app.domain.records import ForecastIdentity, ForecastPayload, ForecastSnapshot
from app.domain.time_windows import abbreviation, format_local, local_iso
from app.services.data_store import breakpoints


def compute_payload_aqi(
    report: ValidationReport, fetched_at: datetime, timezone_name: str
) -> AqiResult:
    """Compute enriched AQI for a validated forecast payload.

    Args:
        report: Validated hourly forecast data.
        fetched_at: UTC instant used as the AQI reference time.
        timezone_name: Timezone used for local AQI labels.

    Returns:
        CPCB-style AQI result including an outlook when available.

    """
    return compute_cpcb_style_aqi(
        report.hours,
        breakpoints(),
        report.completeness,
        now=fetched_at,
        timezone=timezone_name,
        include_outlook=True,
    )


@dataclass(frozen=True)
class PayloadInputs:
    """Inputs required to assemble one enriched forecast payload.

    Args:
        lat: Requested latitude.
        lon: Requested longitude.
        timezone_name: Canonical timezone identifier used for the forecast.
        defaulted: Whether the timezone was substituted for a missing value.
        fetched_at: UTC instant the forecast was fetched.
        zone: Resolved timezone used for display labels.
        report: Validated hourly forecast data.
        aqi: Computed CPCB-style AQI result.
        warnings: Bounded list of user-facing warnings.
        sample_used: Whether the labeled demo sample replaced provider data.
        source: Human-readable provenance source label.

    """

    lat: float
    lon: float
    timezone_name: str
    defaulted: bool
    fetched_at: datetime
    zone: ZoneInfo
    report: ValidationReport
    aqi: AqiResult
    warnings: list[str]
    sample_used: bool
    source: str


@dataclass(frozen=True)
class SnapshotInputs:
    """Inputs required to persist one enriched forecast payload.

    Args:
        key: Cache key under which the snapshot is stored.
        payload: Enriched forecast payload to persist.
        report: Validated hourly forecast data.
        fetched_at: UTC instant the forecast was fetched.
        sample_used: Whether the labeled demo sample replaced provider data.
        ttl_seconds: Lifetime of the stored snapshot.

    """

    key: str
    payload: ForecastPayload
    report: ValidationReport
    fetched_at: datetime
    sample_used: bool
    ttl_seconds: int


def collect_warnings(report: ValidationReport, warning: str | None) -> list[str]:
    """Combine validation errors, suspect labels, and a timezone warning.

    Args:
        report: Validated forecast report.
        warning: Optional timezone warning to append.

    Returns:
        Bounded list of user-facing warnings.

    """
    warnings = report.errors[:20] + (report.suspect[:10] if report.suspect else [])
    if warning:
        warnings.append(warning)
    return warnings


def identity_fields(inputs: PayloadInputs) -> ForecastIdentity:
    """Build location, timestamp, timezone, and provenance fields for a payload.

    Args:
        inputs: Assembled forecast inputs.

    Returns:
        Mapping of identity and provenance fields in payload order.

    """
    return {
        "location": {
            "lat": round(inputs.lat, 1),
            "lon": round(inputs.lon, 1),
            "timezone": inputs.timezone_name,
            "timezone_defaulted": inputs.defaulted,
        },
        "fetched_at": local_iso(inputs.fetched_at, inputs.zone),
        "fetched_at_label": format_local(inputs.fetched_at, inputs.zone),
        "timezone": inputs.timezone_name,
        "timezone_defaulted": inputs.defaulted,
        "timezone_abbreviation": abbreviation(inputs.fetched_at, inputs.zone),
        "provenance": "estimated" if inputs.sample_used else "modeled",
        "source": inputs.source,
    }


def hour_rows(hours: list[HourPoint], zone: ZoneInfo) -> list[JsonObject]:
    """Convert validated hours into JSON-safe rows with local timestamps.

    Args:
        hours: Validated hourly points.
        zone: Local timezone used for display timestamps.

    Returns:
        List of JSON-safe hour mappings.

    """
    return [
        {
            "timestamp": local_iso(point.timestamp, zone),
            **point.values,
            "suspect": list[JsonValue](point.suspect),
        }
        for point in hours
    ]


def build_payload(inputs: PayloadInputs) -> ForecastPayload:
    """Assemble the JSON-safe forecast payload returned by the air service.

    Args:
        inputs: Assembled forecast inputs.

    Returns:
        Enriched forecast mapping including hours, AQI, warnings, and provenance.

    """
    return {
        **identity_fields(inputs),
        "completeness": inputs.report.completeness,
        "aqi": inputs.aqi.model_dump(mode="json"),
        "hours": hour_rows(inputs.report.hours, inputs.zone),
        "warnings": inputs.warnings,
        "demo": inputs.sample_used,
    }


def build_snapshot(inputs: SnapshotInputs) -> ForecastSnapshot:
    """Assemble the repository snapshot derived from an enriched payload.

    Args:
        inputs: Snapshot inputs including the payload and validity window.

    Returns:
        JSON-safe snapshot mapping with an absolute expiry timestamp.

    """
    payload = inputs.payload
    return {
        "key": inputs.key,
        "provider": "sample" if inputs.sample_used else "open-meteo",
        "fetched_at": payload["fetched_at"],
        "provenance": payload["provenance"],
        "completeness": inputs.report.completeness,
        "hours": payload["hours"],
        "expires_at": (inputs.fetched_at + timedelta(seconds=inputs.ttl_seconds)).isoformat(),
        "payload": payload,
    }

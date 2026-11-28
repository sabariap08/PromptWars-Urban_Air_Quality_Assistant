"""Application service exposing deterministic profile parsing."""

from __future__ import annotations

from app.domain.profile import fallback_profile, parse_profile_text


class ProfileService:
    """Parse free-text profile answers without external model calls."""

    def parse(self, members: str, routines: str, housing: str, location: str) -> dict[str, object]:
        """Return a structured profile or a deterministic fallback with reasons."""
        result = parse_profile_text(members, routines, housing, location)
        warnings = list(result.warnings)
        if result.profile is None:
            warnings.append("Using a safe deterministic household profile")
            return {
                "mode": "fallback",
                "reason_code": result.reason_code,
                "warnings": warnings,
                "profile": fallback_profile(),
            }
        return {
            "mode": "parsed",
            "reason_code": None,
            "warnings": warnings,
            "profile": result.profile,
        }

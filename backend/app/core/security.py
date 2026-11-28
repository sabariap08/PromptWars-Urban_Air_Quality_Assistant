"""Token hashing, constant-time verification, pseudonymisation and text hygiene."""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets

_CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f]")


def new_token() -> str:
    """Generate a high-entropy URL-safe bearer token."""
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """Return the SHA-256 hex digest of a token for storage."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def verify_token(token: str, stored_hash: str) -> bool:
    """Compare a token digest with the stored hash in constant time."""
    return hmac.compare_digest(hash_token(token), stored_hash)


def household_reference(household_id: str, secret: str, week: str) -> str:
    """Irreversible per-week pseudonym; never stored alongside a raw household ID in aggregates."""
    message = f"{household_id}|{week}".encode()
    return hmac.new(secret.encode("utf-8"), message, hashlib.sha256).hexdigest()


def sanitize_text(value: str, limit: int = 300) -> str:
    """Remove control characters and bound user text before it reaches prompts or storage."""
    return _CONTROL_CHARS.sub(" ", value).strip()[:limit]


def safe_round_coordinate(value: float, digits: int = 1) -> float:
    """Round a coordinate to at most ``digits`` decimal places for privacy."""
    return round(value, digits)

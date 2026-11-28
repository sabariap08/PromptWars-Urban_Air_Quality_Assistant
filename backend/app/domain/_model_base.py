"""Internal shared base for typed domain models."""

from pydantic import BaseModel, ConfigDict


class DomainModel(BaseModel):
    """Base for typed domain models; extra fields are rejected during validation."""

    model_config = ConfigDict(extra="forbid")

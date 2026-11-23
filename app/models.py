from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


IncidentType = Literal["collision", "closure", "construction", "other"]
Severity = Literal["minor", "moderate", "major", "unknown"]


class Incident(BaseModel):
    id: str = Field(pattern=r"^[a-zA-Z0-9_-]+$")
    road: str
    type: IncidentType
    severity: Severity
    headline: str
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    source_updated_at: datetime | None = None


class SnapshotMeta(BaseModel):
    mode: Literal["demo", "live"]
    source: str
    snapshot_id: str
    fetched_at: datetime
    stale: bool


class IncidentList(BaseModel):
    meta: SnapshotMeta
    items: list[Incident]
    total: int
    limit: int
    offset: int


class IncidentDetail(BaseModel):
    meta: SnapshotMeta
    item: Incident


class Summary(BaseModel):
    meta: SnapshotMeta
    total: int
    by_type: dict[str, int]
    by_severity: dict[str, int]

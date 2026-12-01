from datetime import datetime
from typing import Literal

from pydantic import AwareDatetime, BaseModel, Field


IncidentType = Literal["collision", "closure", "construction", "other"]
Severity = Literal["minor", "moderate", "major", "severe", "unknown"]


class Incident(BaseModel):
    id: str = Field(pattern=r"^[a-zA-Z0-9_-]+$")
    road: str
    type: IncidentType
    severity: Severity
    headline: str
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    source_updated_at: AwareDatetime | None = None


class SnapshotMeta(BaseModel):
    mode: Literal["demo", "live"]
    source: str
    snapshot_id: str
    fetched_at: AwareDatetime
    stale: bool
    collection_outcome: str = "demo"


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
    by_road: dict[str, int] = Field(default_factory=dict)
    by_type: dict[str, int]
    by_severity: dict[str, int]

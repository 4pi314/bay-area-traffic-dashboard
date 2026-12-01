"""Synthetic-only repository. Replace via the backend task, preserving contracts."""

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.models import Incident, SnapshotMeta


class DemoRepository:
    def __init__(self):
        payload = json.loads(Path(__file__).with_name("fixtures").joinpath("incidents.json").read_text())
        self._items = [Incident.model_validate(item) for item in payload["items"]]
        self._fetched_at = datetime.fromisoformat(payload["fetched_at"])
        self._snapshot_id = payload["snapshot_id"]

    def snapshot(self) -> tuple[SnapshotMeta, list[Incident]]:
        return SnapshotMeta(
            mode="demo", source="Synthetic course demo — not 511 data",
            snapshot_id=self._snapshot_id, fetched_at=self._fetched_at,
            stale=datetime.now(timezone.utc) - self._fetched_at > timedelta(minutes=10),
        ), list(self._items)

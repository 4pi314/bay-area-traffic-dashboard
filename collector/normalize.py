"""Normalize documented Open511 event fields; fixtures are synthetic, not captures."""

import hashlib
import math

from app.models import Incident


class InvalidFeed(Exception):
    pass


def representative_point(geometry):
    if not isinstance(geometry, dict):
        raise InvalidFeed()
    depth = {"Point": 0, "MultiPoint": 1, "LineString": 1, "MultiLineString": 2, "Polygon": 2}.get(geometry.get("type"))
    if depth is None:
        raise InvalidFeed()

    def validate(coords, level):
        if not isinstance(coords, list) or not coords:
            raise InvalidFeed()
        if level:
            points = [validate(c, level-1) for c in coords]
            return points[0]
        if len(coords) < 2 or any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in coords):
            raise InvalidFeed()
        lon, lat = coords[:2]
        if not -180 <= lon <= 180 or not -90 <= lat <= 90:
            raise InvalidFeed()
        return lat, lon
    return validate(geometry.get("coordinates"), depth)


def normalize(event):
    if not isinstance(event, dict):
        raise InvalidFeed()
    if event.get("status") == "ARCHIVED":
        return None
    if event.get("status") != "ACTIVE":
        raise InvalidFeed()
    source_id, headline, event_type = event.get("id"), event.get("headline"), event.get("event_type")
    if not all(isinstance(v, str) and v.strip() for v in (source_id, headline, event_type)):
        raise InvalidFeed()
    roads, subtypes = event.get("roads", []), event.get("event_subtypes", [])
    if not isinstance(roads, list) or not all(isinstance(r, dict) and isinstance(r.get("name"), str) for r in roads):
        raise InvalidFeed()
    if not isinstance(subtypes, list) or not all(isinstance(s, str) for s in subtypes):
        raise InvalidFeed()
    closed = any(str(r.get("state", "")).upper() == "CLOSED" for r in roads)
    collision = any("accident" in s.lower() or "collision" in s.lower() for s in subtypes)
    kind = "closure" if closed else "construction" if event_type == "CONSTRUCTION" else "collision" if event_type == "INCIDENT" and collision else "other"
    severity = str(event.get("severity", "UNKNOWN")).lower()
    if severity not in {"minor", "moderate", "major", "severe", "unknown"}:
        severity = "unknown"
    geometry = event.get("geography")
    lat, lon = representative_point(geometry)
    try:
        item = Incident(
            id="ev-"+hashlib.sha256(source_id.encode()).hexdigest(),
            road=", ".join(dict.fromkeys(r["name"] for r in roads)) or "Road not specified",
            type=kind, severity=severity, headline=headline,
            latitude=lat, longitude=lon, source_updated_at=event.get("updated"),
        )
    except ValueError:
        raise InvalidFeed() from None
    return {"item": item.model_dump(mode="json"), "source_event_id": source_id, "geometry": geometry}

import os
from collections import Counter
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.models import IncidentDetail, IncidentList, IncidentType, Severity, Summary
from app.repository import DemoRepository


def create_app(mode: str | None = None) -> FastAPI:
    mode = mode if mode is not None else os.environ.get("DATA_MODE", "demo")
    if mode not in {"demo", "live"}:
        raise ValueError("DATA_MODE must be demo or live")
    app = FastAPI(title="Bay Area Traffic Dashboard", version="0.1.0")
    repo = DemoRepository() if mode == "demo" else None
    static = Path(__file__).with_name("static")
    app.mount("/static", StaticFiles(directory=static), name="static")

    def get_snapshot():
        if repo is None:
            raise HTTPException(503, "Live data integration is not implemented in this starter")
        return repo.snapshot()

    def filters(
        road: Annotated[str | None, Query(max_length=80)] = None,
        type: IncidentType | None = None,
        severity: Severity | None = None,
    ):
        return road, type, severity

    def selected(items, spec):
        road, kind, severity = spec
        return [i for i in items if
                (not road or road.strip().casefold() in i.road.casefold())
                and (not kind or i.type == kind)
                and (not severity or i.severity == severity)]

    @app.get("/", include_in_schema=False)
    def index():
        return FileResponse(static / "index.html")

    @app.get("/healthz")
    def health():
        return {"status": "ok"}

    @app.get("/readyz")
    def ready():
        if repo is None:
            raise HTTPException(503, "Live database integration not configured")
        return {"status": "ready", "mode": "demo", "database_connected": False}

    @app.get("/api/incidents", response_model=IncidentList)
    def incidents(
        spec=Depends(filters), snapshot=Depends(get_snapshot),
        limit: Annotated[int, Query(ge=1, le=200)] = 100,
        offset: Annotated[int, Query(ge=0)] = 0,
    ):
        meta, items = snapshot
        found = sorted(selected(items, spec), key=lambda item: item.id)
        return IncidentList(meta=meta, items=found[offset:offset+limit], total=len(found), limit=limit, offset=offset)

    @app.get("/api/incidents/{incident_id}", response_model=IncidentDetail)
    def detail(incident_id: str, snapshot=Depends(get_snapshot)):
        meta, items = snapshot
        item = next((i for i in items if i.id == incident_id), None)
        if item is None:
            raise HTTPException(404, "Incident not found in active snapshot")
        return IncidentDetail(meta=meta, item=item)

    @app.get("/api/summary", response_model=Summary)
    def summary(spec=Depends(filters), snapshot=Depends(get_snapshot)):
        meta, items = snapshot
        found = selected(items, spec)
        return Summary(meta=meta, total=len(found),
                       by_type=dict(Counter(i.type for i in found)),
                       by_severity=dict(Counter(i.severity for i in found)))

    return app


app = create_app()

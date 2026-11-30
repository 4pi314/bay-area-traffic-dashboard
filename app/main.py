import os
import time
from collections import Counter
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from app.models import IncidentDetail, IncidentList, IncidentType, Severity, Summary
from app.repository import DemoRepository
from app.metrics import Metrics
from db.store import NoSnapshot, PostgresRepository

load_dotenv()


def create_app(mode: str | None = None, repository=None) -> FastAPI:
    mode = mode if mode is not None else os.environ.get("DATA_MODE", "demo")
    if mode not in {"demo", "live"}:
        raise ValueError("DATA_MODE must be demo or live")
    app = FastAPI(title="Bay Area Traffic Dashboard", version="0.1.0")
    dsn = os.environ.get("DATABASE_URL")
    repo = repository if repository is not None else DemoRepository() if mode == "demo" else PostgresRepository(dsn) if dsn else None
    metrics = Metrics()
    static = Path(__file__).with_name("static")
    app.mount("/static", StaticFiles(directory=static), name="static")

    def get_snapshot():
        if repo is None:
            raise HTTPException(503, "Live database integration not configured")
        try:
            meta, items = repo.snapshot()
            metrics.fetched_at = meta.fetched_at.timestamp()
            return meta, items
        except NoSnapshot:
            raise HTTPException(503, "No completed snapshot collected yet") from None
        except Exception:
            raise HTTPException(503, "Snapshot storage unavailable") from None

    @app.middleware("http")
    async def observe(request, call_next):
        started = time.monotonic()
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            # Non-secret instance identity makes Ingress distribution measurable.
            response.headers["X-Traffic-Pod"] = os.environ.get("HOSTNAME", "local")
            response.headers["X-Traffic-Version"] = os.environ.get("APP_VERSION", "unversioned")
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
            response.headers["X-Frame-Options"] = "DENY"
            if request.url.path.startswith("/api/"):
                response.headers["Cache-Control"] = "no-store"
            return response
        finally:
            route = getattr(request.scope.get("route"), "path", "unmatched")
            if route != "/metrics":
                metrics.requests.labels(request.method, route, str(status)).inc()
                metrics.latency.labels(request.method, route).observe(time.monotonic()-started)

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
        if mode == "live":
            try:
                if not repo.ready():
                    raise ValueError()
            except Exception:
                raise HTTPException(503, "Database/schema unavailable") from None
        return {"status": "ready", "mode": mode, "database_connected": mode == "live"}

    @app.get("/metrics", include_in_schema=False)
    def prometheus_metrics():
        if mode == "live" and repo is not None:
            try:
                state = repo.monitoring()
                if state:
                    metrics.fetched_at = state["fetched_at"].timestamp() if state["fetched_at"] else None
                    metrics.budget.set(state["attempts"])
                    metrics.collection_success.set(state["last_outcome"] == "success")
                    metrics.storage_up.set(1)
                else:
                    metrics.storage_up.set(0)
            except Exception:
                metrics.storage_up.set(0)
        return Response(generate_latest(metrics.registry), headers={"Content-Type": CONTENT_TYPE_LATEST})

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

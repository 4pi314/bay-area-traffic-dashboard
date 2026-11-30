"""PostgreSQL snapshot persistence and a shared, durable collector budget."""

import atexit
from threading import Lock
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

import psycopg
from psycopg_pool import ConnectionPool
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from app.models import Incident, SnapshotMeta

COLLECTOR_LOCK = 571511


class NoSnapshot(Exception):
    pass


class BudgetUnavailable(Exception):
    pass


def connect(dsn):
    return psycopg.connect(dsn, autocommit=True, row_factory=dict_row, connect_timeout=5)


def migrate(dsn):
    with connect(dsn) as conn, conn.transaction():
        conn.execute(Path(__file__).with_name("schema.sql").read_text(), prepare=False)


_api_pools = {}
_api_pool_lock = Lock()

def api_pool(dsn):
    # One bounded pool per configured reader DSN/process. Six replicas use at
    # most 36 reader connections, leaving room for collector/migrations.
    with _api_pool_lock:
        if dsn not in _api_pools:
            pool = ConnectionPool(dsn, min_size=0, max_size=6, timeout=5,
                                  kwargs={"autocommit": True, "row_factory": dict_row, "connect_timeout": 5},
                                  open=True)
            atexit.register(pool.close)
            _api_pools[dsn] = pool
        return _api_pools[dsn]


class PostgresRepository:
    def __init__(self, dsn):
        self.dsn = dsn

    def ready(self):
        with api_pool(self.dsn).connection() as conn:
            version = conn.execute("SELECT version FROM schema_version WHERE version=1").fetchone()
            state = conn.execute("SELECT singleton FROM collection_state WHERE singleton=1").fetchone()
            conn.execute("SELECT id FROM incidents LIMIT 0")
            conn.execute("SELECT id FROM snapshots LIMIT 0")
            return bool(version and state)

    def snapshot(self):
        with api_pool(self.dsn).connection() as conn, conn.transaction():
            conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
            row = conn.execute("""
                SELECT s.*, c.last_outcome FROM collection_state c
                JOIN snapshots s ON s.id=c.active_snapshot_id WHERE c.singleton=1
            """).fetchone()
            if not row:
                raise NoSnapshot()
            items = conn.execute("SELECT data FROM incidents WHERE snapshot_id=%s ORDER BY id", (row["id"],)).fetchall()
            return SnapshotMeta(
                mode=row["mode"], source=row["source"], snapshot_id=row["id"],
                fetched_at=row["fetched_at"], collection_outcome=row["last_outcome"],
                stale=datetime.now(timezone.utc)-row["fetched_at"] > timedelta(minutes=10),
            ), [Incident.model_validate(item["data"]) for item in items]

    def monitoring(self):
        with api_pool(self.dsn).connection() as conn:
            row = conn.execute("""SELECT s.fetched_at,c.last_outcome,
                (SELECT count(*) FROM request_attempts WHERE attempted_at > clock_timestamp()-interval '1 hour') AS attempts
                FROM collection_state c LEFT JOIN snapshots s ON s.id=c.active_snapshot_id
                WHERE c.singleton=1""").fetchone()
            return row


class CollectorStore:
    def __init__(self, dsn):
        self.dsn = dsn

    @contextmanager
    def session(self):
        with connect(self.dsn) as conn:
            locked = conn.execute("SELECT pg_try_advisory_lock(%s) AS locked", (COLLECTOR_LOCK,)).fetchone()["locked"]
            try:
                yield CollectorSession(conn) if locked else None
            finally:
                if locked:
                    conn.execute("SELECT pg_advisory_unlock(%s)", (COLLECTOR_LOCK,))


class CollectorSession:
    def __init__(self, conn):
        self.conn = conn

    def reserve_attempt(self):
        # The session-wide advisory lock serializes all collectors using this DB.
        # Commit BEFORE sending so a process crash cannot refund an actual attempt.
        with self.conn.transaction():
            state = self.conn.execute("SELECT next_request_at > clock_timestamp() AS blocked FROM collection_state WHERE singleton=1").fetchone()
            count = self.conn.execute("SELECT count(*) AS n FROM request_attempts WHERE attempted_at > clock_timestamp()-interval '1 hour'").fetchone()["n"]
            if not state or state["blocked"] or count >= 45:
                raise BudgetUnavailable()
            self.conn.execute("INSERT INTO request_attempts DEFAULT VALUES")

    def outcome(self, code):
        # Codes are fixed application constants, never HTTP bodies or URLs.
        self.conn.execute("UPDATE collection_state SET last_outcome=%s,last_attempt_at=clock_timestamp() WHERE singleton=1", (code,))

    def cooldown(self, until):
        self.conn.execute("UPDATE collection_state SET next_request_at=greatest(next_request_at,%s) WHERE singleton=1", (until,))

    def publish(self, records, fetched_at, mode="live"):
        if mode not in {"demo", "live"}:
            raise ValueError("Invalid snapshot mode")
        snapshot_id = str(uuid4())
        source = "Data provided by 511.org" if mode == "live" else "Synthetic course demo — not 511 data"
        with self.conn.transaction():
            self.conn.execute("INSERT INTO snapshots(id,mode,source,fetched_at) VALUES (%s,%s,%s,%s)", (snapshot_id, mode, source, fetched_at))
            for record in records:
                item = Incident.model_validate(record["item"])
                self.conn.execute("INSERT INTO incidents(snapshot_id,id,source_event_id,data,geometry) VALUES (%s,%s,%s,%s,%s)",
                                  (snapshot_id, item.id, record["source_event_id"], Jsonb(item.model_dump(mode="json")), Jsonb(record.get("geometry"))))
            self.conn.execute("UPDATE collection_state SET active_snapshot_id=%s,last_outcome='success',last_attempt_at=clock_timestamp() WHERE singleton=1", (snapshot_id,))
            # Keep one day of budget history and the latest 24 complete snapshots.
            self.conn.execute("DELETE FROM request_attempts WHERE attempted_at < clock_timestamp()-interval '1 day'")
            self.conn.execute("DELETE FROM snapshots WHERE id <> %s AND id NOT IN (SELECT id FROM snapshots ORDER BY created_at DESC LIMIT 24)", (snapshot_id,))
        return snapshot_id

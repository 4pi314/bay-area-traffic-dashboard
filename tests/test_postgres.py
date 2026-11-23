"""Real integration tests. TEST_DATABASE_URL must name a disposable *_test DB."""
import os
import unittest
from datetime import datetime, timedelta, timezone

import psycopg
from fastapi.testclient import TestClient

from app.main import create_app
from collector.normalize import normalize
from db.store import BudgetUnavailable, CollectorStore, NoSnapshot, PostgresRepository, connect, migrate
from test_collector import event

DSN = os.environ.get("TEST_DATABASE_URL")


@unittest.skipUnless(DSN, "Set TEST_DATABASE_URL for a disposable PostgreSQL *_test database")
class PostgresTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with connect(DSN) as conn:
            if not conn.info.dbname.endswith("_test"):
                raise RuntimeError("Refusing destructive test setup outside a *_test database")
        migrate(DSN)

    def setUp(self):
        with connect(DSN) as conn:
            conn.execute("TRUNCATE incidents,collection_state,snapshots,request_attempts RESTART IDENTITY CASCADE")
            conn.execute("INSERT INTO collection_state(singleton) VALUES (1)")
        self.store = CollectorStore(DSN)
        self.repo = PostgresRepository(DSN)

    def test_initialized_empty_store_is_ready_but_data_unavailable(self):
        self.assertTrue(self.repo.ready())
        client = TestClient(create_app("live", self.repo))
        self.assertEqual(client.get("/readyz").status_code, 200)
        self.assertEqual(client.get("/api/incidents").status_code, 503)

    def test_publish_is_shared_and_failure_preserves_active_snapshot(self):
        with self.store.session() as session:
            first = session.publish([normalize(event())], datetime.now(timezone.utc))
            with self.assertRaises(psycopg.errors.UniqueViolation):
                session.publish([normalize(event("test.example/2"))]*2, datetime.now(timezone.utc))
            session.outcome("invalid_feed")
        meta, items = PostgresRepository(DSN).snapshot()
        self.assertEqual((meta.snapshot_id, meta.collection_outcome, len(items)), (first, "invalid_feed", 1))
        with connect(DSN) as conn:
            self.assertEqual(conn.execute("SELECT count(*) AS n FROM snapshots").fetchone()["n"], 1)

    def test_empty_snapshot_replaces_previous_and_demo_stays_demo(self):
        with self.store.session() as session:
            session.publish([normalize(event())], datetime.now(timezone.utc))
            session.publish([], datetime.now(timezone.utc)-timedelta(minutes=11), mode="demo")
        meta, items = self.repo.snapshot()
        self.assertEqual(items, [])
        self.assertEqual(meta.mode, "demo")
        self.assertTrue(meta.stale)

    def test_session_lock_prevents_second_collector(self):
        with self.store.session() as first:
            self.assertIsNotNone(first)
            with self.store.session() as second:
                self.assertIsNone(second)
        with self.store.session() as next_session:
            self.assertIsNotNone(next_session)

    def test_budget_survives_session_restart_and_ages_out(self):
        with self.store.session() as session:
            for _ in range(45): session.reserve_attempt()
        with self.store.session() as session:
            with self.assertRaises(BudgetUnavailable): session.reserve_attempt()
            with connect(DSN) as conn:
                conn.execute("UPDATE request_attempts SET attempted_at=clock_timestamp()-interval '61 minutes'")
            session.reserve_attempt()

    def test_provider_cooldown_survives_session_restart(self):
        with self.store.session() as session:
            session.cooldown(datetime.now(timezone.utc)+timedelta(minutes=10))
        with self.store.session() as session:
            with self.assertRaises(BudgetUnavailable): session.reserve_attempt()

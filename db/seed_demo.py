"""Explicitly seed a demo snapshot into PostgreSQL for offline integration/load tests."""
import json
import os
import sys
from dotenv import load_dotenv
from app.repository import DemoRepository
from db.store import CollectorStore


def main():
    load_dotenv()
    dsn = os.environ.get("COLLECTOR_DATABASE_URL") or os.environ.get("DATABASE_URL")
    if not dsn:
        print('{"outcome":"missing_database_configuration"}')
        return 1
    try:
        with CollectorStore(dsn).session() as session:
            if session is None:
                return 1
            meta, items = DemoRepository().snapshot()
            records = [{"item": i.model_dump(mode="json"), "source_event_id": i.id} for i in items]
            snapshot = session.publish(records, meta.fetched_at, mode="demo")
            print(json.dumps({"outcome": "demo_seeded", "snapshot_id": snapshot}))
            return 0
    except Exception:
        print('{"outcome":"demo_seed_failed"}')
        return 1


if __name__ == "__main__":
    sys.exit(main())

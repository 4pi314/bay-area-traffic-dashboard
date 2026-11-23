import json
import os
import sys
from datetime import datetime, timezone

from dotenv import load_dotenv

from collector.client import CollectionFailure, collect
from db.store import CollectorStore


def main():
    load_dotenv()
    token = os.environ.get("SF511_API_TOKEN")
    dsn = os.environ.get("COLLECTOR_DATABASE_URL") or os.environ.get("DATABASE_URL")
    if not token or not dsn:
        print('{"outcome":"missing_collector_configuration"}')
        return 1
    try:
        with CollectorStore(dsn).session() as session:
            if session is None:
                print('{"outcome":"collector_already_running"}')
                return 0
            try:
                records = collect(token, session)
                snapshot = session.publish(records, datetime.now(timezone.utc))
            except CollectionFailure as error:
                session.outcome(error.code)
                print(json.dumps({"outcome": error.code}))
                return 1
            print(json.dumps({"outcome": "success", "count": len(records), "snapshot_id": snapshot}))
            return 0
    except Exception:
        # Deliberately do not print exception text, traceback, DSN, token or URL.
        print('{"outcome":"collector_storage_or_configuration_error"}')
        return 1


if __name__ == "__main__":
    sys.exit(main())

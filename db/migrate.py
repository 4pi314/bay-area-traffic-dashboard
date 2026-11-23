import json
import os
import sys
from dotenv import load_dotenv
from db.store import migrate


def main():
    load_dotenv()
    dsn = os.environ.get("MIGRATION_DATABASE_URL") or os.environ.get("DATABASE_URL")
    if not dsn:
        print('{"outcome":"missing_database_configuration"}')
        return 1
    try:
        migrate(dsn)
    except Exception:
        print('{"outcome":"migration_failed"}')
        return 1
    print(json.dumps({"outcome": "migrated", "version": 1}))
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Explicit owner-run migration and login-role setup. Passwords are env-only."""
import os
import sys

from dotenv import load_dotenv
from psycopg import sql
from db.store import connect, migrate


def main():
    load_dotenv()
    dsn = os.environ.get("MIGRATION_DATABASE_URL")
    reader, writer = os.environ.get("READER_PASSWORD"), os.environ.get("WRITER_PASSWORD")
    if not dsn or not reader or not writer:
        print('{"outcome":"missing_role_configuration"}')
        return 1
    try:
        migrate(dsn)
        with connect(dsn) as conn, conn.transaction():
            for role, password in [("traffic_api", reader), ("traffic_collector", writer)]:
                exists = conn.execute("SELECT 1 FROM pg_roles WHERE rolname=%s", (role,)).fetchone()
                action = "ALTER" if exists else "CREATE"
                conn.execute(sql.SQL(action+" ROLE {} LOGIN PASSWORD {}").format(sql.Identifier(role), sql.Literal(password)))
                conn.execute(sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(sql.Identifier(conn.info.dbname), sql.Identifier(role)))
                conn.execute(sql.SQL("GRANT USAGE ON SCHEMA public TO {}").format(sql.Identifier(role)))
            conn.execute("GRANT SELECT ON schema_version,snapshots,incidents,collection_state,request_attempts TO traffic_api")
            conn.execute("GRANT SELECT,INSERT,DELETE ON snapshots,incidents,request_attempts TO traffic_collector")
            conn.execute("GRANT SELECT,UPDATE ON collection_state TO traffic_collector")
            conn.execute("GRANT USAGE,SELECT ON SEQUENCE request_attempts_id_seq TO traffic_collector")
        print('{"outcome":"schema_and_roles_ready"}')
        return 0
    except Exception:
        print('{"outcome":"schema_or_role_setup_failed"}')
        return 1


if __name__ == "__main__":
    sys.exit(main())

import os
import unittest
from unittest.mock import patch
from psycopg.errors import InsufficientPrivilege

from db.bootstrap import main
from db.store import connect


@unittest.skipUnless(os.environ.get("TEST_DATABASE_URL"), "Requires disposable PostgreSQL integration service")
class RoleTests(unittest.TestCase):
    def test_api_role_reads_but_cannot_write(self):
        dsn = os.environ["TEST_DATABASE_URL"]
        with connect(dsn) as conn:
            self.assertTrue(conn.info.dbname.endswith("_test"))
        with patch.dict(os.environ, {"MIGRATION_DATABASE_URL": dsn, "READER_PASSWORD": "test-only-reader", "WRITER_PASSWORD": "test-only-writer"}):
            self.assertEqual(main(), 0)
        with connect(dsn) as conn:
            conn.execute("SET ROLE traffic_api")
            conn.execute("SELECT * FROM snapshots LIMIT 1")
            with self.assertRaises(InsufficientPrivilege):
                conn.execute("UPDATE collection_state SET last_outcome='unauthorized' WHERE singleton=1")

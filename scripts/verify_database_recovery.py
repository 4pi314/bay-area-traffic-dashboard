"""Exercise an isolated synthetic PostgreSQL backup/restore, never a cloud database.

Requires TEST_DATABASE_URL for a disposable database whose name ends in _test.
Creates and drops only a new, unique sibling database. Credentials stay env-only.
"""
import contextlib
import io
import json
import os
import secrets
import shutil
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

import psycopg
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo
from psycopg.errors import InsufficientPrivilege
from fastapi.testclient import TestClient

from app.main import create_app
from db.bootstrap import main as bootstrap
from db.seed_demo import main as seed_demo
from db.store import PostgresRepository, connect, migrate, api_pool


def inventory(dsn):
    with connect(dsn) as c:
        state = c.execute('SELECT active_snapshot_id,last_outcome FROM collection_state WHERE singleton=1').fetchone()
        return {'snapshots': c.execute('SELECT count(*) AS n FROM snapshots').fetchone()['n'],
                'incidents': c.execute('SELECT count(*) AS n FROM incidents').fetchone()['n'],
                'active_snapshot_id': state['active_snapshot_id'], 'outcome': state['last_outcome']}


def run(output):
    source = os.environ.get('TEST_DATABASE_URL', '')
    config = conninfo_to_dict(source)
    name = config.get('dbname', '')
    if not name.endswith('_test') or config.get('host') not in {'localhost', '127.0.0.1', '::1'} or config.get('hostaddr', '127.0.0.1') not in {'127.0.0.1', '::1'}:
        raise ValueError('Use a localhost disposable database ending in _test')
    for command in ['pg_dump', 'pg_restore']:
        if not shutil.which(command): raise ValueError('PostgreSQL client tools are required')
    target_name = 'traffic_recovery_' + secrets.token_hex(6) + '_test'
    target = make_conninfo(source, dbname=target_name)
    admin = make_conninfo(source, dbname='postgres')
    reader_pw, writer_pw = secrets.token_urlsafe(24), secrets.token_urlsafe(24)
    report = {'completed_by': 'Alaa Alahmad', 'environment': 'isolated local synthetic PostgreSQL; not GKE',
              'tested_at': datetime.now(timezone.utc).isoformat(), 'checks': {}}
    created = False
    with tempfile.TemporaryDirectory(prefix='traffic-recovery-') as temp:
        archive = Path(temp)/'synthetic.dump'
        try:
            # Explicitly seed the disposable source. No 511 request is possible.
            migrate(source)
            with patch.dict(os.environ, {'COLLECTOR_DATABASE_URL': source}), contextlib.redirect_stdout(io.StringIO()):
                if seed_demo() != 0: raise RuntimeError('Synthetic seed failed')
            before = inventory(source)
            with connect(source) as c:
                report['postgresql_version'] = c.execute('SELECT version() AS v').fetchone()['v']
            env = os.environ.copy()
            # libpq service env avoids credentials on the process argument list.
            for dsn, command in [(source, ['pg_dump', '--format=custom', '--no-owner', '--no-privileges', '--file', str(archive)])]:
                options = conninfo_to_dict(dsn)
                env.update({'PGDATABASE': options['dbname'], 'PGHOST': options['host'], 'PGPORT': options.get('port', '5432'), 'PGUSER': options.get('user', ''), 'PGPASSWORD': options.get('password', '')})
                subprocess.run(command, env=env, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            with connect(admin) as c:
                c.execute(sql.SQL('CREATE DATABASE {}').format(sql.Identifier(target_name))); created = True
            started = time.monotonic(); env['PGDATABASE'] = target
            subprocess.run(['pg_restore', '--dbname', target_name, '--no-owner', '--no-privileges', '--exit-on-error', str(archive)],
                           env={**env, 'PGHOST': config['host'], 'PGPORT': config.get('port', '5432'), 'PGUSER': config.get('user', ''), 'PGPASSWORD': config.get('password', '')},
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            report['restore_seconds'] = round(time.monotonic()-started, 4)
            after = inventory(target)
            assert before == after, 'Restored state differs'
            report['before'] = before; report['after'] = after
            report['checks']['fresh_restore_matches'] = True
            with patch.dict(os.environ, {'MIGRATION_DATABASE_URL': target, 'READER_PASSWORD': reader_pw, 'WRITER_PASSWORD': writer_pw}), contextlib.redirect_stdout(io.StringIO()):
                assert bootstrap() == 0
            reader = make_conninfo(target, user='traffic_api', password=reader_pw)
            writer = make_conninfo(target, user='traffic_collector', password=writer_pw)
            with connect(reader) as c:
                c.execute('SELECT count(*) FROM incidents')
                try:
                    c.execute("UPDATE collection_state SET last_outcome='forbidden' WHERE singleton=1")
                except InsufficientPrivilege: report['checks']['reader_write_rejected'] = True
                else: raise AssertionError('Reader could write')
            with connect(writer) as c:
                with c.transaction(force_rollback=True): c.execute("UPDATE collection_state SET last_outcome='success' WHERE singleton=1")
                for statement in ['CREATE TABLE public.forbidden(x int)', "UPDATE incidents SET id='forbidden'"]:
                    try: c.execute(statement)
                    except InsufficientPrivilege: pass
                    else: raise AssertionError('Writer exceeded intended grants')
            report['checks']['writer_permissions_scoped'] = True
            client = TestClient(create_app('live', repository=PostgresRepository(reader)))
            assert client.get('/readyz').status_code == 200
            listing = client.get('/api/incidents').json(); summary = client.get('/api/summary').json()
            assert listing['meta']['mode'] == 'demo'
            assert listing['total'] == summary['total'] == 5
            assert listing['meta']['snapshot_id'] == before['active_snapshot_id']
            report['checks']['restored_api_list_summary_readiness'] = True
            report['checks']['synthetic_provenance_preserved'] = True
            api_pool(reader).close()
            report['status'] = 'passed'
        finally:
            if created:
                with connect(admin) as c:
                    c.execute(sql.SQL('DROP DATABASE {} WITH (FORCE)').format(sql.Identifier(target_name)))
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({'outcome': 'isolated_restore_verified', 'report': str(output)}))


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('test-artifacts/database-recovery.json'))
    args = parser.parse_args()
    try: run(args.output)
    except Exception:
        # Never print a DSN, libpq exception or subprocess environment.
        print('{"outcome":"isolated_restore_failed","detail":"Inspect the isolated test setup; no credentials printed"}')
        raise SystemExit(1)

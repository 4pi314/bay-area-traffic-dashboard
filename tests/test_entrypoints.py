"""Guard CLI failure modes and redaction without making provider requests."""
import contextlib
import io
import json
import os
import unittest
from unittest.mock import MagicMock, patch

from collector import run
from collector.client import CollectionFailure
from db import bootstrap, migrate, seed_demo


class EntryPointTests(unittest.TestCase):
    def invoke(self, module, env, patches=()):
        output = io.StringIO()
        with contextlib.ExitStack() as stack:
            stack.enter_context(patch.dict(os.environ, env, clear=True))
            stack.enter_context(patch.object(module, 'load_dotenv'))
            for item in patches: stack.enter_context(item)
            stack.enter_context(contextlib.redirect_stdout(output))
            result = module.main()
        self.assertNotIn('private-test-sentinel', output.getvalue())
        return result, json.loads(output.getvalue())

    def test_missing_configuration_never_starts_collection(self):
        with patch.object(run, 'collect') as collect:
            code, data = self.invoke(run, {})
        self.assertEqual(code, 1); collect.assert_not_called()
        self.assertEqual(data['outcome'], 'missing_collector_configuration')

    def test_collector_lock_contention_is_a_noop(self):
        store = MagicMock(); store.session.return_value.__enter__.return_value = None
        with patch.object(run, 'collect') as collect:
            code, data = self.invoke(run, {'SF511_API_TOKEN': 'test', 'COLLECTOR_DATABASE_URL': 'test'},
                                     [patch.object(run, 'CollectorStore', return_value=store)])
        collect.assert_not_called(); self.assertEqual(code, 0)
        self.assertEqual(data['outcome'], 'collector_already_running')

    def test_collection_failure_records_code_without_publishing(self):
        store = MagicMock(); session = store.session.return_value.__enter__.return_value
        code, data = self.invoke(run, {'SF511_API_TOKEN': 'test', 'COLLECTOR_DATABASE_URL': 'test'},
            [patch.object(run, 'CollectorStore', return_value=store), patch.object(run, 'collect', side_effect=CollectionFailure('invalid_feed'))])
        self.assertEqual(code, 1); self.assertEqual(data['outcome'], 'invalid_feed')
        session.outcome.assert_called_once_with('invalid_feed'); session.publish.assert_not_called()

    def test_collector_success_publishes_complete_result(self):
        store = MagicMock(); session = store.session.return_value.__enter__.return_value
        session.publish.return_value = 'synthetic-id'
        code, data = self.invoke(run, {'SF511_API_TOKEN': 'test', 'COLLECTOR_DATABASE_URL': 'test'},
            [patch.object(run, 'CollectorStore', return_value=store), patch.object(run, 'collect', return_value=[])])
        self.assertEqual((code, data['count'], data['outcome']), (0, 0, 'success'))
        session.publish.assert_called_once()

    def test_storage_failure_does_not_print_exception(self):
        code, data = self.invoke(run, {'SF511_API_TOKEN': 'test', 'COLLECTOR_DATABASE_URL': 'test'},
            [patch.object(run, 'CollectorStore', side_effect=RuntimeError('private-test-sentinel'))])
        self.assertEqual(code, 1); self.assertEqual(data['outcome'], 'collector_storage_or_configuration_error')

    def test_missing_database_and_role_configuration(self):
        for module, expected in [(migrate, 'missing_database_configuration'), (bootstrap, 'missing_role_configuration'), (seed_demo, 'missing_database_configuration')]:
            with self.subTest(module=module.__name__):
                code, data = self.invoke(module, {})
                self.assertEqual(code, 1); self.assertEqual(data['outcome'], expected)

    def test_migration_error_is_redacted(self):
        code, data = self.invoke(migrate, {'MIGRATION_DATABASE_URL': 'test'},
            [patch.object(migrate, 'migrate', side_effect=RuntimeError('private-test-sentinel'))])
        self.assertEqual((code, data['outcome']), (1, 'migration_failed'))

    def test_migration_reports_success(self):
        code, data = self.invoke(migrate, {'MIGRATION_DATABASE_URL': 'test'}, [patch.object(migrate, 'migrate')])
        self.assertEqual((code, data['version']), (0, 1))

    def test_bootstrap_error_is_redacted(self):
        code, data = self.invoke(bootstrap, {'MIGRATION_DATABASE_URL': 'test', 'READER_PASSWORD': 'test', 'WRITER_PASSWORD': 'test'},
            [patch.object(bootstrap, 'migrate', side_effect=RuntimeError('private-test-sentinel'))])
        self.assertEqual((code, data['outcome']), (1, 'schema_or_role_setup_failed'))

    def test_seed_error_is_redacted(self):
        code, data = self.invoke(seed_demo, {'COLLECTOR_DATABASE_URL': 'test'},
            [patch.object(seed_demo, 'CollectorStore', side_effect=RuntimeError('private-test-sentinel'))])
        self.assertEqual((code, data['outcome']), (1, 'demo_seed_failed'))

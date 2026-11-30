import csv
import tempfile
import unittest
from pathlib import Path
from loadtests.run_benchmarks import evaluate, validate_host


class BenchmarkGuardTests(unittest.TestCase):
    def test_rejects_provider_tiles_credentials_and_public_http(self):
        for host in ['https://api.511.org', 'https://tile.openstreetmap.org', 'https://server.arcgisonline.com',
                     'http://example.com', 'https://user:password@example.com', 'https://example.com/?api_key=test']:
            with self.subTest(host=host), self.assertRaises(ValueError): validate_host(host)
        self.assertEqual(validate_host('http://127.0.0.1:8000/'), 'http://127.0.0.1:8000')
        self.assertEqual(validate_host('https://example.com/'), 'https://example.com')

    def test_measured_csv_error_rate_and_percentiles(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'stats.csv'
            with path.open('w', newline='') as f:
                w = csv.DictWriter(f, fieldnames=['Name','Request Count','Failure Count','Requests/s','50%','95%','99%'])
                w.writeheader(); w.writerow({'Name':'Aggregated','Request Count':100,'Failure Count':2,'Requests/s':10,'50%':12,'95%':80,'99%':130})
            actual = evaluate(path)
        self.assertEqual(actual['error_rate'], .02)
        self.assertEqual(actual['p95_ms'], 80)

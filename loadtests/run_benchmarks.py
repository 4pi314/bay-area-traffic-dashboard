"""Repeatable cached-API benchmark. Default: 60s warmup + 600s per measured run."""
import argparse
import csv
import json
import os
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

import httpx


def validate_host(host):
    u = urlsplit(host)
    forbidden = ('511.org', '511sf.org', 'openstreetmap.org', 'arcgisonline.com', 'nationalmap.gov')
    if not u.hostname or u.username or u.password or u.query or u.fragment or u.path not in {'', '/'}:
        raise ValueError('Use only the application origin, with no credentials, path or query')
    if any(u.hostname == h or u.hostname.endswith('.'+h) for h in forbidden):
        raise ValueError('Never benchmark provider or basemap services')
    if u.scheme != 'https' and not (u.scheme == 'http' and u.hostname in {'localhost', '127.0.0.1', '::1'}):
        raise ValueError('Public targets require trusted HTTPS')
    return host.rstrip('/')


def evaluate(stats_file):
    with stats_file.open(newline='') as handle:
        rows = list(csv.DictReader(handle))
    row = next(r for r in rows if r['Name'] == 'Aggregated')
    count, failures = int(row['Request Count']), int(row['Failure Count'])
    return {'requests': count, 'failures': failures, 'error_rate': failures/count if count else None,
            'requests_per_second': float(row['Requests/s']),
            'p50_ms': float(row['50%']), 'p95_ms': float(row['95%']), 'p99_ms': float(row['99%'])}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--host', required=True); p.add_argument('--configuration', choices=['fixed-1', 'fixed-2', 'hpa'], required=True)
    p.add_argument('--environment', choices=['local-smoke', 'gke'], required=True)
    p.add_argument('--users', type=int, nargs='+', default=[50, 100, 200]); p.add_argument('--warmup', type=int, default=60)
    p.add_argument('--seconds', type=int, default=600); p.add_argument('--spawn-rate', type=int, default=10)
    p.add_argument('--output', type=Path, default=Path('benchmark-output'))
    p.add_argument('--image-digest', default='local-unversioned'); p.add_argument('--generator-location', required=True)
    p.add_argument('--operator-confirmed', action='store_true')
    args = p.parse_args()
    try: host = validate_host(args.host)
    except ValueError as e: p.error(str(e))
    if min(args.users) < 1 or args.seconds < 1 or args.warmup < 1 or args.spawn_rate < 1: p.error('Durations, users and spawn rate must be positive')
    if args.environment == 'gke' and (not args.operator_confirmed or args.seconds < 600 or args.warmup < 60 or not args.image_digest.startswith('sha256:')):
        p.error('GKE evidence requires operator confirmation, a digest, >=60s warmup and >=600s measured time')
    if args.environment == 'local-smoke' and urlsplit(host).hostname not in {'localhost', '127.0.0.1', '::1'}: p.error('Local smoke must target localhost')
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    out = args.output/stamp/args.configuration; out.mkdir(parents=True, exist_ok=False)
    version = subprocess.run([sys.executable, '-m', 'locust', '--version'], check=True, capture_output=True, text=True).stdout.strip()
    with httpx.Client(timeout=10, trust_env=False) as client:
        first = client.get(host+'/api/summary'); first.raise_for_status(); initial = first.json()
    if initial['meta']['mode'] != 'demo': p.error('Seed a labelled synthetic database snapshot before benchmarks; do not benchmark the changing live dataset')
    results = []
    for users in args.users:
        root = out/str(users); root.mkdir()
        base = [sys.executable, '-m', 'locust', '-f', 'loadtests/locustfile.py', '--headless', '--host', host,
                '--users', str(users), '--spawn-rate', str(args.spawn_rate), '--stop-timeout', '10']
        # Warmup is a separate process/output, so it cannot contaminate measured percentiles.
        subprocess.run(base+['--run-time', str(args.warmup)+'s', '--csv', str(root/'warmup')], check=True)
        completed = subprocess.run(base+['--run-time', str(args.seconds)+'s', '--csv', str(root/'measured'), '--csv-full-history'])
        summary = evaluate(root/'measured_stats.csv')
        with httpx.Client(timeout=10, trust_env=False) as client:
            response = client.get(host+'/api/summary'); response.raise_for_status(); final = response.json()
        same = initial['meta']['snapshot_id'] == final['meta']['snapshot_id']
        summary.update({'users': users, 'dataset_unchanged': same, 'locust_exit_code': completed.returncode,
                        'target_p95_under_500ms': summary['p95_ms'] < 500 if users == 100 else None,
                        'target_errors_under_1_percent': summary['error_rate'] < .01 if users == 100 and summary['error_rate'] is not None else None})
        results.append(summary)
        report = {'completed_by': 'Alaa Alahmad', 'environment': args.environment, 'host': host, 'configuration': args.configuration,
                  'run_started_utc': stamp, 'locust_version': version, 'python_version': platform.python_version(),
                  'generator_location': args.generator_location, 'image_digest': args.image_digest,
                  'dataset_mode': initial['meta']['mode'], 'dataset_snapshot_id': initial['meta']['snapshot_id'],
                  'dataset_count': initial['total'], 'warmup_seconds': args.warmup, 'measured_seconds': args.seconds,
                  'spawn_rate': args.spawn_rate, 'results': results,
                  'limitation': 'Local smoke is not GKE performance evidence. Attach cluster specs, CPU/memory/replica samples and scale timings for GKE runs.'}
        (out/'summary.json').write_text(json.dumps(report, indent=2)+'\n')
        if not same: raise SystemExit('Snapshot changed: run is invalid for comparison; evidence retained')
    print(json.dumps({'outcome': 'runs_recorded', 'report': str(out/'summary.json')}))


if __name__ == '__main__': main()

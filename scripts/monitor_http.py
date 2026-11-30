"""Record bounded HTTP availability samples with curl-compatible timing fields."""
import argparse
import csv
import time
from datetime import datetime, timezone
from pathlib import Path
import httpx
from loadtests.run_benchmarks import validate_host


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--host', required=True); p.add_argument('--samples', type=int, default=180)
    p.add_argument('--output', type=Path, default=Path('test-artifacts/http-monitor.csv'))
    args = p.parse_args(); host = validate_host(args.host)
    if not 1 <= args.samples <= 3600: p.error('Use 1–3600 samples')
    args.output.parent.mkdir(parents=True, exist_ok=True); failures = 0
    with args.output.open('w', newline='') as f:
        writer = csv.writer(f); writer.writerow(['utc', 'status', 'seconds', 'pod', 'outcome'])
        for _ in range(args.samples):
            started = time.monotonic(); status, pod, outcome = 0, '', 'connection_error'
            try:
                with httpx.Client(timeout=5, trust_env=False) as c: r = c.get(host+'/api/summary')
                status, pod = r.status_code, r.headers.get('X-Traffic-Pod', '')
                outcome = 'success' if status == 200 else 'http_error'
            except httpx.HTTPError: pass
            failures += outcome != 'success'
            writer.writerow([datetime.now(timezone.utc).isoformat(), status, round(time.monotonic()-started, 6), pod, outcome]); f.flush()
            time.sleep(1)
    print(f'Successful: {args.samples-failures} | Failed: {failures} | Saved: {args.output}')
    return int(bool(failures))


if __name__ == '__main__': raise SystemExit(main())

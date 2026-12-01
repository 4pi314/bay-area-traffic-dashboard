"""Sample the public API to record actual replica identities, never infer balance."""
import argparse
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import httpx
from loadtests.run_benchmarks import validate_host


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--host', required=True); p.add_argument('--samples', type=int, default=60)
    p.add_argument('--output', type=Path, default=Path('test-artifacts/distribution.json'))
    args = p.parse_args(); host = validate_host(args.host)
    if not 2 <= args.samples <= 200: p.error('Use 2–200 controlled requests')
    pods = Counter(); failures = 0; missing = 0
    for _ in range(args.samples):
        # Independent connections reduce keep-alive affinity effects at the ingress.
        try:
            with httpx.Client(timeout=5, trust_env=False) as c: r = c.get(host+'/api/summary')
            if r.status_code != 200: failures += 1; continue
            pod = r.headers.get('X-Traffic-Pod')
            if not pod: missing += 1
            else: pods[pod] += 1
        except httpx.HTTPError: failures += 1
    report = {'completed_by': 'Alaa Alahmad', 'checked_at': datetime.now(timezone.utc).isoformat(),
              'samples': args.samples, 'failures': failures, 'missing_identity': missing, 'requests_by_pod': dict(pods),
              'multiple_replicas_observed': len(pods) >= 2,
              'interpretation': 'Observes sampled responses only; not a guarantee of uniform distribution or zero downtime.'}
    args.output.parent.mkdir(parents=True, exist_ok=True); args.output.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report))
    return 0 if len(pods) >= 2 and not failures and not missing else 1


if __name__ == '__main__': raise SystemExit(main())

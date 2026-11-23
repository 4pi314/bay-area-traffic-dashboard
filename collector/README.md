# Collector

Implemented in normalize.py, client.py and run.py. Run once with python -m collector.run after configuring an ignored local .env and migrated PostgreSQL database. Compose instructions are in docs/runbook.md.

The client always requests the fixed HTTPS events endpoint. It extracts only validated offset/limit from pagination and never follows arbitrary next URLs or reuses their token. All records/pages must validate before publication. Equal duplicate events are deduplicated; conflicting duplicates reject the run. Empty complete feeds are valid.

One PostgreSQL session lock spans collection. Each attempt is committed to a shared rolling-hour budget before sending. The budget is 45/hour, including pages and retries. Provider Retry-After cooldown is persisted and prevents the next scheduled run from immediately retrying. Do not run other clients with the shared token outside this coordination.

Normalization retains source IDs, optional updated times and geometry, and uses the first geometry coordinate for map placement (not a centroid or full closure outline). Unknown incidents are not assumed to be collisions. Complete road closure takes precedence in the UI category; SEVERE remains severe.

Tests use invented event fixtures, not captured 511 data. Authenticated source compatibility still needs one controlled live verification. Do not enable the suspended CronJob until that succeeds.

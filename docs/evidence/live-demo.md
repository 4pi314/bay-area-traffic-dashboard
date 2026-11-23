# Live deployment evidence

## Captured November 22, 2026, Pacific time

Alaa supplied three original screenshots in the Cloud Computing Infrastructure project conversation. Their original filenames are image(20261123-051842).png, image(20261123-051904).png and image(20261123-051916).png. The originals remain attached to that project for use in the final report and presentation.

## Observations

- The browser displays the public dashboard at https://bay-traffic.34-55-172-0.sslip.io/ with provider attribution, road/type/severity filters, the incident map and 22 matching incidents.
- The summary response shows meta.mode=live, source=Data provided by 511.org, stale=false and collection_outcome=success.
- Its fetched_at timestamp is 2026-11-23T05:16:04.824421Z, equivalent to November 22 at 9:16:04 PM Pacific.
- The summary total is 22. Type counts are closure 1, construction 17, other 3 and collision 1. Severity counts are unknown 18, minor 3 and moderate 1. Each set adds up to the total.
- The incidents response at /api/incidents?offset=0 shows another successful, fresh live snapshot fetched at 2026-11-23T05:18:05.069439Z. It contains incident coordinates, source update times and real provider descriptions.
- Snapshot identifiers differ between the two responses. Their collection times are about two minutes apart, consistent with the configured collection interval. Confirm the CronJob status and its successful Jobs separately.
- The supplied Cloud Shell publisher output reports completed staging and production certificate readiness checks and verified public API requests. It logged an initial certificate error before retries succeeded and the public URLs printed.

## Evidence boundaries

These are user-supplied browser screenshots and Cloud Shell output. The assistant's external web fetch was blocked by its retrieval environment. This record is not an independent cluster inspection or a benchmark.

The screenshots support live integration, source attribution, API output and freshness at capture time. They do not establish performance targets, load distribution across replicas, autoscaling, recovery or monitoring readiness. The map screenshot also documents the aerial view still needing review.

## Next evidence

Capture kubectl top nodes, the traffic-api HPA status and successful collector Jobs. Verify capacity before installing the prepared Prometheus/Grafana stack. Record metrics target health, the actual dashboard panels and sanitized Cloud Logging entries. BJ's performance work remains assigned through issue #2 and its Trello card.

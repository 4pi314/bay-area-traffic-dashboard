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

## Monitoring evidence captured November 22 at about 10:04 PM Pacific

The later screenshots image(20261123-060354).png and image(20261123-060409).png show Grafana receiving API and Kubernetes metrics after the preview-origin correction. The displayed window contains sparse API requests and histogram-estimated p95 points near 50 ms. Snapshot age repeatedly resets on approximately a two-minute cycle, latest collection success remains 1, provider attempts in the rolling hour rise from about 19 to 25, available API replicas remain at 2, and observed API CPU usage is approximately 0.010–0.013 cores.

The API errors panel is empty. The existing query selects 5xx-labelled counters, whose series may be absent before any observed error. A subsequent query update provides zero while ordinary API request samples exist. That display change requires updating the dashboard ConfigMap and checking Grafana.

These screenshots establish telemetry under light usage. Benchmarks, scale-out and recovery measurements remain pending. Memory and storage panels are cut off and need separate evidence.

## Memory, storage and Cloud Logging evidence

Alaa supplied image(20261123-061244).png and image(20261123-061303).png. One screenshot shows the lower Grafana panels with two available API replicas, approximately 87.5–88 MiB combined API memory, API CPU measurements and minimum storage connectivity fixed at 1. The Cloud Shell screenshot shows Cloud Logging entries for container api with HTTP 200 responses to /metrics, /readyz and /healthz around 2026-11-23T06:11:35Z through 06:11:49Z.

This confirms API log ingestion and the displayed memory/database-connectivity gauges. Collector outcome entries have not been captured in the supplied Cloud Logging screenshot. Separate benchmark, pod-replacement and rolling-update evidence remains pending.

## Single-pod recovery evidence

The operator supplied a completed deletion/replacement test and 90 successful HTTP requests spanning 106 seconds. See [the recovery report](recovery/single-pod.md) and its transcribed response record. Both API pods were Ready at the final check. Rolling restart/version rollout, rollback and HPA scale-out remain pending.

## Rolling restart evidence

The restart completed, with 89 HTTP 200 responses and one five-second timeout in 90 sampled requests. Both replacement pods landed on one worker. The screenshot image(20261123-062540).png records the rollout and placement. See [the restart report](recovery/rolling-restart.md) and its response CSV. Timeout diagnosis, revised scheduling/draining if warranted, and a repeat availability check remain pending. This restart is separate from a new-image rollout or rollback.

## Successful rolling restart retest

After the targeted placement/shutdown patch, Alaa supplied a completed restart with two Ready replacements on separate workers and monitor totals of 120 successes / 0 failures. Restart began at 06:41:38 UTC and follow-up checks finished at 06:42:11 UTC. See [the retest report](recovery/rolling-restart-retest.md). The full timing CSV remains in the operator's Cloud Shell and has not been copied into this repository. The initial failed run is retained; root cause remains unconfirmed. Versioned image update/rollback, HPA/load benchmarks and database recovery remain pending.

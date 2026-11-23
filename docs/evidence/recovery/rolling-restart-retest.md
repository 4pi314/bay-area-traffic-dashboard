# Rolling restart retest after placement and shutdown changes

## Operator-supplied result

Alaa supplied the completed restart output, the monitor's final request row, the aggregate counters and the saved CSV path. The assistant did not independently inspect the cluster. The full CSV has not been supplied to the repository, so no additional per-request timing statistics have been calculated.

## Configuration and application

The preceding live inspection confirmed the personal GKE context, two Ready workers, CPU usage about 13% on each and memory usage 48% / 42%. The API used maxSurge 1 / maxUnavailable 0, zero minimum ready seconds, a 30-second termination budget, preferred hostname spread and no lifecycle hook. Its image was:

`us-central1-docker.pkg.dev/project-779f06c2-8c83-42c2-adf/traffic/api@sha256:26b81139328b7b9b27badd73c30cc03bee106783189713425f67ea9189fc9cf2`

The operator applied the reviewed targeted patch after a successful server-side dry run. It set minReadySeconds 5, terminationGracePeriodSeconds 45, a 15-second Python preStop delay, and hostname spread with maxSkew 1, minDomains 2, DoNotSchedule and matchLabelKeys pod-template-hash. No image field was patched. That configuration rollout completed with ReplicaSet traffic-api-7955bd68f6 and two Ready replacements on different workers.

## Monitored restart

- Restart command started at 2026-11-23T06:41:38Z, November 22 at 10:41:38 PM Pacific.
- The rollout and follow-up pod/history checks finished at 06:42:11Z. These command-boundary timestamps are 33 seconds apart; they do not measure the exact completion of every old pod's termination.
- Deployment rollout status reported success. Revision history listed revisions 1 through 4. The replacement ReplicaSet was traffic-api-5467577ff8.
- traffic-api-5467577ff8-nfsth was 1/1 Ready on gke-bay-traffic-demo-default-pool-b68c45b3-g56k, IP 10.92.0.75.
- traffic-api-5467577ff8-xkgsz was 1/1 Ready on gke-bay-traffic-demo-default-pool-b68c45b3-14lg, IP 10.92.1.19.
- Immediate follow-up output also showed one predecessor Completed and another Terminating.
- The monitor reported Successful: 120 | Failed: 0.
- Its file was saved in the operator's Cloud Shell at /home/alaa_alahmad97sy/traffic-restart-retest-20261123T064128Z.csv. Its filename timestamp precedes the restart, and the final supplied request began at 06:43:51Z.
- Final supplied row, using columns started_utc,curl_exit,http_code,dns_s,connect_s,tls_s,first_byte_s,total_s:

```csv
2026-11-23T06:43:51Z,0,200,0.001530,0.042073,0.091851,0.172015,0.172075
```

## Presentation claim and limits

“After strengthening pod placement and shutdown handling, a monitored rolling restart completed with two Ready API replicas on separate workers and 120 successful sampled requests with zero observed failures.”

Retain [the initial restart result](rolling-restart.md), which recorded one timeout in 90 samples and same-worker placement. The clean retest supports this observed maintenance window. It does not establish the original timeout's cause, continuous availability between samples, a new-image update, rollback, multi-user benchmarks or HPA scale-out. Preserve/export the full CSV from Cloud Shell before teardown. BJ retains performance/HPA ownership.

CI passed for the configuration commit 1b13257208e4ea598bc355b216dc09b64d08a8bc: https://github.com/4pi314/bay-area-traffic-dashboard/actions/runs/45124974429. This follow-up adds operator evidence only.

## Full request CSV subsequently supplied

The uploaded resume bundle contains the full monitor CSV. It was parsed and confirms 120 requests, all curl exit 0 / HTTP 200, from 2026-11-23T06:41:28Z through 06:43:51Z. The complete [request record](rolling-restart-retest-http.csv) is now copied into this repository. Earlier sections describe what was available at the time of the initial report. No extra latency/performance benchmark claim is made from these low-rate maintenance samples.

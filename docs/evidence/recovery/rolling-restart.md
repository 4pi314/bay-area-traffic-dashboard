# Rolling restart observation

## Operator evidence

Alaa supplied Cloud Shell output and the screenshot image(20261123-062540).png in the project conversation. The screenshot remains attached there. This is an operator-supplied record, not an independent cluster inspection. The screenshot shows pod replacement, ReplicaSet counts and rollout history; the HTTP samples come from the separately supplied text log.

## Observed result

- The restart of Deployment traffic-api completed successfully. Revision 2 has ReplicaSet traffic-api-6f4bc9fbf4 with desired/current/ready counts of 2/2/2. The previous ReplicaSet has 0/0/0.
- Replacement pods traffic-api-6f4bc9fbf4-5929v and traffic-api-6f4bc9fbf4-h9rfq are both Ready. Both landed on worker gke-bay-traffic-demo-default-pool-b68c45b3-g56k.
- The previous pod traffic-api-6fd4874745-gcvzg was still Terminating on worker gke-bay-traffic-demo-default-pool-b68c45b3-14lg in the immediate post-rollout listing.
- The accompanying request log spans 2026-11-23 06:23:04–06:24:55 UTC, or November 22 at 10:23:04–10:24:55 PM Pacific. Of 90 sampled requests, 89 returned HTTP 200. The request started at 06:23:28 UTC timed out after 5001 milliseconds with curl exit 28 and HTTP 000. The next request, started at 06:23:34, returned HTTP 200.
- HTTP 000 is curl's lack of an HTTP response, not a server response code. This run does not establish uninterrupted availability. The failed request is retained in [the transcribed sample record](rolling-restart-http.csv).

## Interpretation and remaining checks

The Deployment controller completed the restart, but the sampled availability check recorded a failure. The exact cause of that timeout is not established by these outputs. Root-cause diagnosis needs cluster events, live Deployment settings and relevant API/ingress logs. A transient client/network issue or request draining during pod termination are possible explanations, not findings.

At the time of this initial run, the API manifest used a preferred topology spread constraint (ScheduleAnyway), allowing co-location. The operator later confirmed the live template matched it. That placement reduced API resilience to loss of the worker. A subsequent configuration change and repeat test are recorded separately.

This was a restart of the existing application image. It does not demonstrate deployment of a new image, rollback, HPA scale-out or multi-user performance. Preserve the previous single-pod recovery result separately. Fix and repeat the rollout availability check before presenting this as a successful availability demonstration.

## Follow-up

The operator applied stricter per-revision hostname spread and a shutdown delay, then completed [a successful monitored retest](rolling-restart-retest.md) with 120 successes and zero failures. The initial timeout remains part of the record. Its cause is unconfirmed.

# Single API pod recovery

## Operator evidence

Alaa supplied the command output and three screenshots named image(20261123-061853).png, image(20261123-061903).png and image(20261123-061913).png. The screenshots and pasted terminal output remain in the project conversation. This report records that supplied evidence.

The personal GKE cluster is bay-traffic-demo in us-central1-a, project project-779f06c2-8c83-42c2-adf. The request target was https://bay-traffic.34-55-172-0.sslip.io/api/summary. Scheduled live collection remained active.

## Method and result

The operator checked for at least two ready API replicas and captured their placement on two different worker nodes. The operator deleted only traffic-api-6fd4874745-5wmnk. The Deployment replaced it with traffic-api-6fd4874745-wr64s. The surviving pod traffic-api-6fd4874745-gcvzg remained present. The final output shows both pods 1/1 Running on different nodes, with the replacement at age 13 seconds.

In a separate terminal, a sequential client sent 90 HTTPS requests with a five-second timeout and a one-second pause after each request. All 90 recorded responses were HTTP 200. The first timestamp is 2026-11-23T06:16:32Z and the last is 2026-11-23T06:18:18Z, an elapsed span of 106 seconds. The pauses and request durations make this longer than 90 seconds.

The [response record](single-pod-http.csv) transcribes the timestamps and response codes supplied by the operator. It contains 90 samples, all successful.

## Interpretation and limits

The test demonstrates automatic single-pod replacement and successful sampled requests while the operator performed the replacement. It does not measure every request or establish a continuous availability guarantee. Pod age at the final check does not establish exact end-to-end recovery time. This test uses the existing application image and two replicas, so version rollout, rollback, scale-out, multi-user benchmarks and database recovery remain separate work.

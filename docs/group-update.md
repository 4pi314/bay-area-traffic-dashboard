# Group update draft

Prepared for Alaa to copy to the group. Not sent by the assistant.

Guys, quick project update. I would estimate the core technical build is roughly 80% complete. That is a planning estimate, not 80% of the final submission or a guaranteed grade.

I have the dashboard and Python API running on GCP with live 511 traffic data, shared PostgreSQL, Docker images in Artifact Registry, two GKE API replicas, public HTTPS, Grafana/Prometheus monitoring and API Cloud Logging. I also tested recovery. Deleting one API pod gave 90 successful requests, and after improving pod placement and shutdown handling, the rolling restart test gave 120 successful requests with zero failures. The code and evidence are on GitHub, and Trello now shows the verified completed work.

I am backing up and taking the cloud deployment offline to stop charges while we are not using it. Please coordinate with me before cloud tests so we can schedule reactivation. You can still work locally, review code and prepare the report.

BJ, I still need the performance and autoscaling work: the one-replica/two-replica/HPA comparisons, the 50/100/200-user runs, raw results, latency/throughput/error figures and scaling evidence. Please prepare the harness and test plan now, then we will agree a live test window.

Omar and Abdoulie, please agree between you who will handle the database restore/security checks and who will assemble the final report, presentation slides and evidence. Please confirm your split and send me your progress. Everyone needs to review the open PRs and understand and present their contribution.

The remaining plan is map cleanup, a new-image rollout and rollback, database restore/security verification, BJ's benchmarks/HPA evidence, then final report/slides and a group demo rehearsal. Please update your Trello tasks and share your GitHub usernames if access is still missing.

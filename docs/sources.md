# Sources and data-use notes

Reviewed November 30, 2026. Recorded deployment evidence verifies live collection, trusted HTTPS, the redesigned dashboard and measured API scale-out.

| Source | Design use / limitation |
| --- | --- |
| [511 SF Bay traffic data](https://511.org/open-data/traffic) | Official incidents source: active/planned events on major highways in the nine-county Bay Area; default 60 requests/3,600 seconds/token. Follow its linked current technical specification and data agreement before using or retaining real samples. Not evidence of complete city street coverage. |
| [Artifact Registry transition](https://docs.cloud.google.com/artifact-registry/docs/transition/transition-from-gcr) | Google documents Container Registry shutdown and recommends Artifact Registry. Record this substitution in the course report. |
| [Kubernetes ingress-nginx retirement](https://kubernetes.io/blog/2025/11/11/ingress-nginx-retirement/) | Explains retirement of community ingress-nginx; controller choice is Traefik while retaining required Ingress resources. |
| [Kubernetes HPA](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/) | Implementation reference; demonstrate actual metrics/scale-out, not just YAML. |
| [Kubernetes CronJobs](https://kubernetes.io/docs/concepts/workloads/controllers/cron-jobs/) | Scheduled collection; Forbid is supplemented with shared locking/budgeting. |
| [Esri World Imagery](https://www.arcgis.com/home/item.html?id=10df2279f9684e4a9f6a7f08febac2a9) | Current aerial layer replaces patchy USGS regional imagery. Preserve service attribution and review usage terms for deployment. Historical imagery is independent of incident timestamps. |
| [MapLibre globe example](https://maplibre.org/maplibre-gl-js/docs/examples/globe/) | Globe projection and camera interface; WebGL capability varies, so 2D/list fallbacks remain. |
| [OpenStreetMap tile policy](https://operations.osmfoundation.org/policies/tiles/) | Display map attribution, avoid bulk/offline prefetch and never benchmark third-party tiles. Review hosting policy before public deployment. |
| Supplied Group Project.pdf | Primary course scope and information literacy rubric. Separate Canvas screenshots establish design/final submission times. |

Synthetic fixtures in app/fixtures/ were created for development and contain no real 511 incidents. Severity and locations in those fixtures are invented examples. Preserve this distinction in screenshots and demonstrations. Expand this log with actual source-field mappings, schema decisions, license review and benchmark evidence as the team implements them.

Implementation references additionally reviewed: the current 511 traffic specification linked from the traffic-data page (version 1.8, August 17, 2026), its 2026 data agreement, official Traefik Kubernetes setup and cert-manager HTTP-01 documentation. The UI places the required source acknowledgement and link near live data access. Tests use independently invented events. The collector follows documented pagination fields while rejecting off-host links; earlier operator snapshots demonstrate authenticated collection; revalidate on the resumed deployment.

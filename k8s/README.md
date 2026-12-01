# Kubernetes configuration

base/ contains Namespace, service accounts, observer Role, PostgreSQL StatefulSet/PVC, bootstrap Job, API Deployment/Service/HPA/PDB, suspended collector CronJob and NetworkPolicies. ingress/ contains Traefik values and Let's Encrypt staging/production issuer templates.

These are reviewable templates, not evidence of a deployed cluster. Replace application image placeholders with Artifact Registry digests, create restricted Secrets, and validate DNS/network assumptions in the actual GKE cluster. Read docs/runbook.md before applying.

The collector starts suspended. The API account cannot read Kubernetes Secrets through its API token because no token is mounted; credentials required by the container arrive through Secret references. Team RoleBindings require confirmed identities and are intentionally not invented.

NetworkPolicy default-denies namespace ingress/egress with explicit DNS, database, ingress-controller, monitoring and collector HTTPS allowances. The collector's standard NetworkPolicy permits public TCP 443; the application additionally restricts requests to the fixed provider host. Verify the actual GKE resolver and policy enforcement.

No paid resource creation is performed automatically by this repository. Do not infer successful HPA/TLS/recovery from rendered YAML.

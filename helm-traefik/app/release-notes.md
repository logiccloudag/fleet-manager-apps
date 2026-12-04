# Release Notes

## 1.5.0

- Chart: traefik-restricted 0.5.0 (FM-2034). Fix: the pod failed on OpenShift and MicroShift. On OpenShift (API group `security.openshift.io/v1`) the chart now sets no `runAsUser`, `runAsGroup` and `fsGroup`: the restricted SCC assigns them from the namespace's UID range and rejects fixed IDs (`runAsUser 65532 must be in [1000140000, 1000149999]`). On any other cluster it still uses UID and GID 65532. The chart value `openshift` (`auto`, `true`, `false`) overrides the detection. `runAsNonRoot`, seccomp `RuntimeDefault`, no privilege escalation and dropped capabilities stay.

## 1.4.0

- Margo PR4 form (deployment profile `key`, `placementConstraints` instead of `deviceConstraints`) for fleet-manager since its PR4 cut-over (FM-2030). The chart and the compose package are unchanged.
- The CPU core request of the rc3 constraints is dropped: PR4 placement constraints have no counterpart for fractional cores. The architectures, memory and storage values stay.

## 1.3.1

- Chart: traefik-restricted 0.3.0 → 0.4.0, with the same content as 0.3.0 on `main`. 0.3.0 was also published by the `rc2` branch with other content, so `main` could not publish it, and devices installed `rc2`'s chart. `main` now uses its own version range (see README.md, "rc2").

## 1.3.0

- Image: `ghcr.io/logiccloudag/margo-images/traefik:v3.8.0`, a copy of `docker.io/library/traefik:v3.8.0` (v3.7.19 before).
- Chart: traefik-restricted 0.2.4 → 0.3.0.
- Automatic update by the weekly upstream check (FM-1631).

## 1.2.4

- Chart: traefik-restricted 0.2.4. Fix: with a NodePort or ClusterIP Service, Traefik logged `ERR Error while updating ingress status error="node port service type is not supported when cluster scope resources lookup is disabled"` on every sync. The chart set `ingressEndpoint.publishedService` for every Service type, but Traefik cannot read node addresses without cluster-scope lookups. The chart now sets it only for `serviceType` `LoadBalancer`; with other types Traefik leaves the Ingress status (ADDRESS) unchanged. Routing was never affected.

## 1.2.3

- The catalog names the vendor, Traefik Labs, instead of logiccloud, which only packages the app.
- New license file `license.txt`: the upstream license text, MIT (Traefik).
- No change to the chart or images.

## 1.2.2

- Image: `ghcr.io/logiccloudag/margo-images/traefik:v3.7.19`, a copy of `docker.io/library/traefik:v3.7.19` (v3.7.17 before).
- Chart: traefik-restricted 0.2.2 → 0.2.3.
- Automatic update by the weekly upstream check (FM-1631).

## 1.2.1

- Image: `ghcr.io/logiccloudag/margo-images/traefik:v3.7.17`, a copy of `docker.io/library/traefik:v3.7.17` (v3.7.16 before).
- Chart: traefik-restricted 0.2.1 → 0.2.2.
- Automatic update by the weekly upstream check (FM-1631).

## 1.2.0

- Margo rc3 ApplicationDescription (apiVersion v1, deviceConstraints); no change to the chart or images.

## 1.1.1

- Image: `ghcr.io/logiccloudag/margo-images/traefik:v3.7.16`, a copy of `docker.io/library/traefik:v3.7.16` (v3.7.14 before).
- Chart: traefik-restricted 0.2.0 → 0.2.1.
- Automatic update by the weekly upstream check (FM-1631).

## 1.1.0

- The image now comes from `ghcr.io/logiccloudag/margo-images/traefik:v3.7.14`, a copy of `docker.io/library/traefik:v3.7.14` with the same multi-arch digest, pulled by digest. Devices no longer need a `docker.io` mirror. Chart: traefik-restricted 0.2.0.

## 1.0.1

- `webNodePort` and `ingressClass` may now be left empty, as their
  descriptions say (automatic node port; serve unannotated Ingresses).
  fleet-manager showed them as required. The chart is unchanged
  (traefik-restricted 0.1.0).

## 1.0.0

Initial release.

- The chart is traefik-restricted 0.1.0, a small logiccloud chart in
  `helm-traefik/chart`, published to
  `oci://ghcr.io/logiccloudag/margo-charts/traefik-restricted`. The upstream
  Traefik chart cannot be used: it ships 25 CRDs, which Helm always installs
  and the kubernetes-agent may never create.
- Application: Traefik v3.7.14, official image
  `docker.io/library/traefik:v3.7.14`, pinned by digest (MIT).
- Serves the Kubernetes Ingresses of the agent's namespace only
  (`disableClusterScopeResources`, no IngressClass object). On a cluster
  shared by several agents, each agent's Traefik routes only its own apps.
- HTTP entry point only. The Service is a NodePort by default
  (`serviceType`, `servicePort`, `webNodePort`).
- Runs under Pod Security `restricted`: UID 65532, seccomp `RuntimeDefault`,
  no privilege escalation, all capabilities dropped, read-only root file
  system. Renders a ServiceAccount, a Role, a RoleBinding, a Service and a
  Deployment.
- **Requires a kubernetes-agent whose Role allows workload RBAC**: the
  opt-in chart value `workloadPermissions.rbac=true` (KA-211, off by
  default). Agents without it, or older ones, fail with `forbidden` on the
  Role.

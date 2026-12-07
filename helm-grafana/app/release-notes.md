# Release Notes

## 1.9.0

- The chart is now grafana-restricted 0.4.0, wrapping the upstream grafana-community grafana 14.7.1 chart (13.7.0 before; FM-1730). The Grafana image stays 13.3.2-distroless (the chart's appVersion).
- Upstream 14.0.0 added a values schema that rejects a string where a boolean or integer is expected. The wrapper now sets `persistence.enabled` as a boolean, so the fixed parameter `persistenceEnabled` is removed. A new patch (`chart/patches/0002-service-port-string.patch`) lets `service.port` be a string, because the `servicePort` setting always arrives as a string.
- Upstream 14.6.0: the liveness probe calls `/healthz` instead of `/api/health`, so a database outage no longer restarts the pods. The readiness probe is unchanged.
- Upstream 14.4.0: pod templates no longer carry the `helm.sh/chart` label, so an upgrade rolls the pod only when the configuration or image changes. The upgrade from 1.8.0 still restarts Grafana once.
- The compose package is unchanged.

## 1.8.0

- Image: `ghcr.io/logiccloudag/margo-images/grafana:13.3.2-distroless`, a copy of `docker.io/grafana/grafana:13.3.2-distroless` (13.2.4-distroless before).
- Compose package 1.4.0 with the new image.
- Automatic update by the weekly upstream check (FM-1631).

## 1.7.0

- The chart is now grafana-restricted 0.2.0 (FM-2034), a thin wrapper around the upstream grafana-community grafana 13.7.0 chart (it was the upstream chart itself). Fix 1: the `init-chown-data` init container (runs as root, violates Pod Security `restricted`) is switched off by a typed wrapper value. The parameter that was meant to do it (an empty string) never reached the chart, because the workload manager omits an empty parameter value; the same holds for the RBAC objects and the test resources, which are now off in the wrapper too.
- Fix 2: the pod failed on OpenShift and MicroShift. On OpenShift (API group `security.openshift.io/v1`) the chart now sets no `runAsUser`, `runAsGroup` and `fsGroup`: the restricted SCC assigns them from the namespace's UID range and rejects fixed IDs (`runAsUser 472 must be in [1000140000, 1000149999]`). On any other cluster it still uses UID, GID and fsGroup 472. The chart value `global.openshift` (`auto`, `true`, `false`) overrides the detection. The upstream chart is patched for this (`chart/patches/0001-openshift-ids.patch`); packaging applies the patch to the pinned, digest-checked upstream chart.
- The compose package is unchanged.

## 1.6.0

- Margo PR4 form (deployment profile `key`, `placementConstraints` instead of `deviceConstraints`) for fleet-manager since its PR4 cut-over (FM-2030). The chart and the compose package are unchanged.
- The CPU core request of the rc3 constraints is dropped: PR4 placement constraints have no counterpart for fractional cores. The architectures, memory and storage values stay.

## 1.5.0

- New setting `allowEmbedding` (section Sharing): `[security] allow_embedding` in `grafana.ini`, set through Grafana's environment override `GF_SECURITY_ALLOW_EMBEDDING`. `true` lets other web pages show Grafana in an iframe; `false` (the default, as in Grafana) keeps browsers from embedding it. An embedded dashboard still needs a login, or a public dashboard (`publicDashboards`).
- Compose package 1.3.0. The chart is unchanged.

## 1.4.0

- New setting `publicDashboards` (section Sharing): `[public_dashboards] enabled` in `grafana.ini`, set through Grafana's environment override `GF_PUBLIC_DASHBOARDS_ENABLED`. `true` (the default, as in Grafana) allows sharing a dashboard through a public link without login; `false` switches public dashboards off, and existing public links stop working.
- Compose package 1.2.0. The chart is unchanged.

## 1.3.2

- Compose package 1.1.1: the image is referenced by tag only (`ghcr.io/logiccloudag/margo-images/grafana:13.2.4-distroless`), without `@sha256:` digest. The FLECS device agent rejected the `tag@digest` form with Docker error 400 "invalid reference format", which also aborted the other deployments on the device. The image and its digest are unchanged; the tag is immutable in `ghcr.io/logiccloudag/margo-images`.

## 1.3.1

- The catalog names the vendor, Grafana Labs, instead of logiccloud, which only packages the app.
- New license file `license.txt`: the upstream license text, AGPL-3.0 (Grafana).
- No change to the chart or images.

## 1.3.0

- Margo rc3 ApplicationDescription (apiVersion v1, deviceConstraints); no change to the chart or images.

## 1.2.0

- Chart: grafana 13.2.7 → 13.7.0 (unchanged mirror).
- Image: `ghcr.io/logiccloudag/margo-images/grafana:13.2.4-distroless`, a copy of `docker.io/grafana/grafana:13.2.4-distroless` (13.2.3-distroless before).
- Compose package 1.1.0 with the new image.
- Automatic update by the weekly upstream check (FM-1631).

## 1.1.0

- New compose deployment profile (`compose`), package `oci://ghcr.io/logiccloudag/margo-compose/grafana` 1.0.0. The settings administrator user, administrator password and service port (the host port) apply to it. An empty administrator password means Grafana's default `admin`, which Grafana asks to change at the first login.
- The image now comes from `ghcr.io/logiccloudag/margo-images/grafana:13.2.3-distroless`, a copy of `docker.io/grafana/grafana:13.2.3-distroless` with the same multi-arch digest, pulled by digest. Devices no longer need a `docker.io` mirror. The chart is unchanged; fixed parameters set the image.

## 1.0.2

- `adminPassword` and `adminExistingSecret` may now be left empty (an empty password lets the chart generate one; an empty Secret name uses the password). fleet-manager showed them as required. The chart is unchanged.

## 1.0.1

- Documents the cluster requirement: **Kubernetes 1.25 or later**. The
  chart declares `kubeVersion: ^1.25.0-0`, so the device agent refuses the
  install on older clusters, for example MicroShift 4.8 (Kubernetes 1.21),
  with "chart requires kubeVersion ... incompatible with Kubernetes v1.21.x".
  Margo has no field for a minimum Kubernetes version, so fleet-manager
  still offers the app for such devices. The kubernetes-agent needs 0.25.4
  or later (KA-201) to evaluate the constraint against the real cluster.
- No chart or parameter change (chart grafana 13.2.7).

## 1.0.0

Initial release.

- Chart: grafana 13.2.7 from grafana-community (Apache-2.0), mirrored
  unchanged to `oci://ghcr.io/logiccloudag/margo-charts/grafana`.
- Application: Grafana 13.2.3, image `docker.io/grafana/grafana:13.2.3-distroless`.
- Runs under Pod Security `restricted`: the chart's defaults (UID 472,
  seccomp `RuntimeDefault`, all capabilities dropped, read-only root file
  system) plus `initChownData.enabled=""` (no root init container).
- Namespace-scoped only: `rbac.create=""` (no Role, RoleBinding or
  ClusterRole) and no `helm test` resources.
- Data on a 5Gi PVC of the cluster default StorageClass.

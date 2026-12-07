# Release Notes

## 1.4.1

- Image: `ghcr.io/logiccloudag/margo-images/node-red:4.1.12`, a copy of `docker.io/nodered/node-red:4.1.12` (4.1.2 before).
- Compose package 1.0.2 with the new image.
- Automatic update by the weekly upstream check (FM-1631).

## 1.4.0

- The chart is now node-red-restricted 0.2.0 (FM-2034), a thin wrapper around the upstream schwarzit node-red 0.40.2 chart (it was the upstream chart itself). On OpenShift (API group `security.openshift.io/v1`) the chart now sets no `runAsUser`, `runAsGroup` and `fsGroup`: the restricted SCC assigns them from the namespace's UID range and rejects fixed IDs (`runAsUser 1000 must be in [1000140000, 1000149999]`). On any other cluster it still uses UID and GID 1000 (fsGroup 1000). The chart value `global.openshift` (`auto`, `true`, `false`) overrides the detection. The upstream chart is patched for this (`chart/patches/0001-openshift-ids.patch`).
- RBAC objects are now switched off by a typed wrapper value. The parameter that was meant to do it (an empty string) never reached the chart, because the workload manager omits an empty parameter value.
- The compose package is unchanged.

## 1.3.0

- Margo PR4 form (deployment profile `key`, `placementConstraints` instead of `deviceConstraints`) for fleet-manager since its PR4 cut-over (FM-2030). The chart and the compose package are unchanged.
- The CPU core request of the rc3 constraints is dropped: PR4 placement constraints have no counterpart for fractional cores. The architectures, memory and storage values stay.

## 1.2.2

- Compose package 1.0.1: the image is referenced by tag only (`ghcr.io/logiccloudag/margo-images/node-red:4.1.2`), without `@sha256:` digest. The FLECS device agent rejected the `tag@digest` form with Docker error 400 "invalid reference format", which also aborted the other deployments on the device. The image and its digest are unchanged; the tag is immutable in `ghcr.io/logiccloudag/margo-images`.

## 1.2.1

- The catalog names the vendor, OpenJS Foundation, instead of logiccloud, which only packages the app.
- New license file `license.txt`: the upstream license text, Apache-2.0 (Node-RED).
- No change to the chart or images.

## 1.2.0

- Margo rc3 ApplicationDescription (apiVersion v1, deviceConstraints); no change to the chart or images.

## 1.1.0

- New compose deployment profile (`compose`), package `oci://ghcr.io/logiccloudag/margo-compose/node-red` 1.0.0. The service port (the host port) applies to it. The editor has no login: publish the port only on a trusted network.
- The image now comes from `ghcr.io/logiccloudag/margo-images/node-red:4.1.2`, a copy of `docker.io/nodered/node-red:4.1.2` with the same multi-arch digest, pulled by digest. Devices no longer need a `docker.io` mirror. The chart is unchanged; fixed parameters set the image.

## 1.0.0

Initial release.

- Chart: node-red 0.40.2 from schwarzit (Apache-2.0), mirrored unchanged to
  `oci://ghcr.io/logiccloudag/margo-charts/node-red`.
- Application: Node-RED 4.1.2, image `docker.io/nodered/node-red:4.1.2`.
- Runs under Pod Security `restricted` with the chart's defaults (UID 1000,
  seccomp `RuntimeDefault`, all capabilities dropped).
- Namespace-scoped only: `rbac.enabled=""` (no Role or RoleBinding).
- Flows and installed nodes on a 5Gi PVC of the cluster default
  StorageClass.
- The editor has no login. It is reachable only through the ClusterIP
  Service.

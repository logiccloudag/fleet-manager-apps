# Release Notes

## 2.4.0

- Chart: mosquitto-restricted 0.4.0 (FM-2034). Fix: the pod failed on OpenShift and MicroShift. On OpenShift (API group `security.openshift.io/v1`) the chart now sets no `runAsUser`, `runAsGroup` and `fsGroup`: the restricted SCC assigns them from the namespace's UID range and rejects fixed IDs (`runAsUser 1883 must be in [1000140000, 1000149999]`). On any other cluster it still uses UID and GID 1883 and fsGroup 1883. The chart value `openshift` (`auto`, `true`, `false`) overrides the detection. `runAsNonRoot`, seccomp `RuntimeDefault`, no privilege escalation and dropped capabilities stay.
- The compose package is unchanged.

## 2.3.0

- Margo PR4 form (deployment profile `key`, `placementConstraints` instead of `deviceConstraints`) for fleet-manager since its PR4 cut-over (FM-2030). The chart and the compose package are unchanged.
- The CPU core request of the rc3 constraints is dropped: PR4 placement constraints have no counterpart for fractional cores. The architectures, memory and storage values stay.

## 2.2.3

- Image: `ghcr.io/logiccloudag/margo-images/eclipse-mosquitto:2.1.4-alpine`, a copy of `docker.io/library/eclipse-mosquitto:2.1.4-alpine` (2.1.2-alpine before).
- Chart: mosquitto-restricted 0.2.0 → 0.2.1.
- Compose package 1.0.2 with the new image.
- Automatic update by the weekly upstream check (FM-1631).

## 2.2.2

- Compose package 1.0.1: the image is referenced by tag only (`ghcr.io/logiccloudag/margo-images/eclipse-mosquitto:2.1.2-alpine`), without `@sha256:` digest. The FLECS device agent rejected the `tag@digest` form with Docker error 400 "invalid reference format", which also aborted the other deployments on the device. The image and its digest are unchanged; the tag is immutable in `ghcr.io/logiccloudag/margo-images`.

## 2.2.1

- The catalog names the vendor, Eclipse Foundation, instead of logiccloud, which only packages the app.
- New license file `license.txt`: the upstream license text, EPL-2.0 OR EDL-1.0 (BSD-3-Clause) (Eclipse Mosquitto).
- No change to the chart or images.

## 2.2.0

- Margo rc3 ApplicationDescription (apiVersion v1, deviceConstraints); no change to the chart or images.

## 2.1.0

- New compose deployment profile (`compose`), package `oci://ghcr.io/logiccloudag/margo-compose/mosquitto` 1.0.0. The listener port, service port (the host port) and anonymous access apply to it. The new settings user name and password (compose only) create a password file with one user in memory; a compose package carries no Secret.
- The image now comes from `ghcr.io/logiccloudag/margo-images/eclipse-mosquitto:2.1.2-alpine`, a copy of `docker.io/library/eclipse-mosquitto:2.1.2-alpine` with the same multi-arch digest, pulled by digest. Devices no longer need a `docker.io` mirror. Chart: mosquitto-restricted 0.2.0.

## 2.0.1

- `authExistingSecret` may now be left empty (no password file). fleet-manager showed it as required. The chart is unchanged.

## 2.0.0

- The chart is now mosquitto-restricted 0.1.0, a small logiccloud chart in
  `helm-mosquitto/chart`, published to
  `oci://ghcr.io/logiccloudag/margo-charts/mosquitto-restricted`. It replaces
  the TrueCharts chart (AGPL-3.0, Kubernetes 1.33 or later).
- Application: Eclipse Mosquitto 2.1.2, official image
  `docker.io/library/eclipse-mosquitto:2.1.2-alpine`, pinned by digest
  (EPL-2.0/EDL-1.0).
- Works on Kubernetes 1.21 and later, including MicroShift.
- **Anonymous access is disabled by default.** Clients authenticate against a
  `mosquitto_passwd` password file in an existing Secret
  (`authExistingSecret`, key `authPasswordFileKey`). A non-root init
  container copies it into a memory-backed volume, owned by the broker's user
  with mode 0600, because mosquitto 2.1 cannot read a Secret volume's
  symlinked key. A changed Secret takes effect on the next pod start.
- Runs under Pod Security `restricted`: UID 1883, seccomp `RuntimeDefault`,
  no privilege escalation, all capabilities dropped, read-only root file
  system. Renders only a ConfigMap, a Service, a PVC and a Deployment.
- Parameters: listener port, Service port and type, persistence on or off,
  volume size, resources.

## 1.0.0

Initial release (TrueCharts mosquitto 18.10.0).

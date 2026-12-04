"""Pod Security "restricted" and OpenShift UID rules for rendered pods (FM-2034).

Pure functions over the pod specs of rendered Kubernetes objects. Used by
scripts/lib/margo_check.py (the `rendered` and `pod-security` commands) and
tested by scripts/tests/test_pod_security.py.

Two rule sets:

* restricted_problems(pod): the Pod Security Standard "restricted" profile.
  Pod and every container, init containers and ephemeral containers too.
* fixed_id_problems(pod): on OpenShift, SCC "restricted-v2" assigns runAsUser,
  runAsGroup and fsGroup from the namespace's UID range and rejects any other
  value (for example "runAsUser 65532 must be in [1000140000, 1000149999]").
  The kubernetes-agent's namespaces may not use the anyuid or nonroot SCC. A
  chart rendered for OpenShift therefore sets none of the three, at pod or
  container level.
"""

# Allowed volume types of "restricted" (hostPath and the like are not).
RESTRICTED_VOLUME_TYPES = {
    "configMap", "csi", "downwardAPI", "emptyDir", "ephemeral",
    "persistentVolumeClaim", "projected", "secret",
}
ALLOWED_ADDED_CAPABILITIES = {"NET_BIND_SERVICE"}
ID_FIELDS = ("runAsUser", "runAsGroup", "fsGroup")


def pod_specs(doc):
    """The pod specs of one rendered object (Pod, CronJob, or any kind with
    spec.template.spec: Deployment, StatefulSet, DaemonSet, Job, ReplicaSet)."""
    kind = doc.get("kind")
    spec = doc.get("spec") or {}
    if kind == "Pod":
        return [spec]
    if kind == "CronJob":
        return [((spec.get("jobTemplate") or {}).get("spec") or {}).get("template", {}).get("spec") or {}]
    template = spec.get("template")
    if isinstance(template, dict) and isinstance(template.get("spec"), dict):
        return [template["spec"]]
    return []


def containers_of(pod):
    return (pod.get("initContainers") or []) + (pod.get("containers") or []) + (pod.get("ephemeralContainers") or [])


def restricted_problems(pod):
    """What keeps `pod` from passing Pod Security "restricted": a list of text."""
    problems = []
    for field in ("hostNetwork", "hostPID", "hostIPC"):
        if pod.get(field):
            problems.append(f"{field} is true")
    psc = pod.get("securityContext") or {}
    for v in pod.get("volumes") or []:
        bad = [k for k in v if k != "name" and k not in RESTRICTED_VOLUME_TYPES]
        if bad:
            problems.append(f"volume {v.get('name')!r} uses {bad}")
    for c in containers_of(pod):
        name = c.get("name")
        sc = c.get("securityContext") or {}
        for p in c.get("ports") or []:
            if p.get("hostPort"):
                problems.append(f"container {name}: hostPort {p['hostPort']}")
        if sc.get("privileged"):
            problems.append(f"container {name}: privileged")
        if sc.get("allowPrivilegeEscalation") is not False:
            problems.append(f"container {name}: allowPrivilegeEscalation is not false")
        caps = sc.get("capabilities") or {}
        if "ALL" not in (caps.get("drop") or []):
            problems.append(f"container {name}: capabilities.drop does not contain ALL")
        added = [a for a in caps.get("add") or [] if a not in ALLOWED_ADDED_CAPABILITIES]
        if added:
            problems.append(f"container {name}: adds capabilities {added}")
        if sc.get("runAsNonRoot", psc.get("runAsNonRoot")) is not True:
            problems.append(f"container {name}: runAsNonRoot is not true")
        if sc.get("runAsUser", psc.get("runAsUser")) == 0:
            problems.append(f"container {name}: runAsUser is 0")
        seccomp = (sc.get("seccompProfile") or psc.get("seccompProfile") or {}).get("type")
        if seccomp not in ("RuntimeDefault", "Localhost"):
            problems.append(f"container {name}: seccompProfile is {seccomp!r}, not RuntimeDefault")
        for field in ("runAsNonRoot", "allowPrivilegeEscalation"):
            if isinstance(sc.get(field), str):
                problems.append(f"container {name}: {field} is the string {sc[field]!r} (the API server rejects it)")
    return problems


def fixed_id_problems(pod):
    """Fixed runAsUser, runAsGroup or fsGroup in a pod rendered for OpenShift."""
    problems = []
    psc = pod.get("securityContext") or {}
    for field in ID_FIELDS:
        if field in psc:
            problems.append(f"pod securityContext sets {field} {psc[field]!r}")
    for c in containers_of(pod):
        sc = c.get("securityContext") or {}
        for field in ID_FIELDS:
            if field in sc:
                problems.append(f"container {c.get('name')}: securityContext sets {field} {sc[field]!r}")
    return problems

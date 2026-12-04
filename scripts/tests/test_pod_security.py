"""Unit tests of scripts/lib/pod_security.py and its use in margo_check.py
(FM-2034). Run: python3 -m unittest discover -s scripts/tests"""

import copy
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

import yaml

LIB = os.path.join(os.path.dirname(__file__), "..", "lib")
sys.path.insert(0, LIB)
REPO = os.path.join(os.path.dirname(__file__), "..", "..")

import margo_check  # noqa: E402
import pod_security  # noqa: E402


def container(**security):
    sc = {"allowPrivilegeEscalation": False, "capabilities": {"drop": ["ALL"]}}
    sc.update(security)
    return {"name": "app", "image": "i", "securityContext": sc}


def pod(**overrides):
    spec = {
        "securityContext": {"runAsNonRoot": True, "seccompProfile": {"type": "RuntimeDefault"}},
        "containers": [container()],
    }
    spec.update(overrides)
    return spec


def deployment(spec):
    return {"kind": "Deployment", "metadata": {"name": "d"}, "spec": {"template": {"spec": spec}}}


class RestrictedTest(unittest.TestCase):
    def test_compliant_pod(self):
        self.assertEqual(pod_security.restricted_problems(pod()), [])

    def test_without_fixed_ids_is_compliant(self):
        # OpenShift: the SCC assigns the IDs, runAsNonRoot stays.
        self.assertEqual(pod_security.restricted_problems(pod()), [])

    def test_privileged(self):
        self.assertTrue(pod_security.restricted_problems(pod(containers=[container(privileged=True)])))

    def test_privilege_escalation_missing_or_true(self):
        for sc in ({"capabilities": {"drop": ["ALL"]}}, {"allowPrivilegeEscalation": True, "capabilities": {"drop": ["ALL"]}}):
            c = {"name": "a", "securityContext": sc}
            self.assertTrue(pod_security.restricted_problems(pod(containers=[c])), sc)

    def test_capabilities_not_dropped(self):
        self.assertTrue(pod_security.restricted_problems(pod(containers=[container(capabilities={"drop": ["NET_RAW"]})])))

    def test_added_capability(self):
        self.assertTrue(pod_security.restricted_problems(
            pod(containers=[container(capabilities={"drop": ["ALL"], "add": ["SYS_ADMIN"]})])))

    def test_net_bind_service_is_allowed(self):
        self.assertEqual(pod_security.restricted_problems(
            pod(containers=[container(capabilities={"drop": ["ALL"], "add": ["NET_BIND_SERVICE"]})])), [])

    def test_run_as_non_root_missing(self):
        p = pod(securityContext={"seccompProfile": {"type": "RuntimeDefault"}})
        self.assertTrue(pod_security.restricted_problems(p))

    def test_run_as_non_root_on_the_container_is_enough(self):
        p = pod(securityContext={"seccompProfile": {"type": "RuntimeDefault"}}, containers=[container(runAsNonRoot=True)])
        self.assertEqual(pod_security.restricted_problems(p), [])

    def test_run_as_user_zero(self):
        self.assertTrue(pod_security.restricted_problems(pod(containers=[container(runAsUser=0)])))

    def test_seccomp_missing_or_unconfined(self):
        self.assertTrue(pod_security.restricted_problems(pod(securityContext={"runAsNonRoot": True})))
        p = pod(securityContext={"runAsNonRoot": True, "seccompProfile": {"type": "Unconfined"}})
        self.assertTrue(pod_security.restricted_problems(p))

    def test_host_namespaces(self):
        for field in ("hostNetwork", "hostPID", "hostIPC"):
            self.assertTrue(pod_security.restricted_problems(pod(**{field: True})), field)

    def test_host_path_volume(self):
        p = pod(volumes=[{"name": "h", "hostPath": {"path": "/"}}])
        self.assertTrue(pod_security.restricted_problems(p))

    def test_allowed_volumes(self):
        p = pod(volumes=[{"name": "a", "emptyDir": {}}, {"name": "b", "configMap": {"name": "c"}},
                         {"name": "c", "persistentVolumeClaim": {"claimName": "x"}}])
        self.assertEqual(pod_security.restricted_problems(p), [])

    def test_host_port(self):
        c = container()
        c["ports"] = [{"containerPort": 80, "hostPort": 80}]
        self.assertTrue(pod_security.restricted_problems(pod(containers=[c])))

    def test_init_container_is_checked(self):
        # The Grafana 1.6.0 init-chown-data container (FM-2034).
        init = {"name": "init-chown-data", "image": "busybox", "securityContext": {"runAsNonRoot": False, "runAsUser": 0}}
        problems = pod_security.restricted_problems(pod(initContainers=[init]))
        self.assertTrue(any("init-chown-data" in p for p in problems))

    def test_init_container_without_security_context(self):
        problems = pod_security.restricted_problems(pod(initContainers=[{"name": "i", "image": "x"}]))
        self.assertTrue(any("container i" in p for p in problems))

    def test_string_booleans_are_rejected(self):
        p = pod(containers=[container(allowPrivilegeEscalation="false")])
        self.assertTrue(pod_security.restricted_problems(p))


class FixedIdTest(unittest.TestCase):
    def test_no_ids(self):
        self.assertEqual(pod_security.fixed_id_problems(pod()), [])

    def test_pod_level_ids(self):
        for field in ("runAsUser", "runAsGroup", "fsGroup"):
            p = pod()
            p["securityContext"][field] = 1000
            self.assertEqual(len(pod_security.fixed_id_problems(p)), 1, field)

    def test_container_level_ids(self):
        for field in ("runAsUser", "runAsGroup"):
            p = pod(containers=[container(**{field: 65532})])
            self.assertEqual(len(pod_security.fixed_id_problems(p)), 1, field)

    def test_init_container_ids(self):
        p = pod(initContainers=[container(runAsUser=1883)])
        self.assertEqual(len(pod_security.fixed_id_problems(p)), 1)

    def test_zero_is_also_fixed(self):
        p = pod(containers=[container(runAsGroup=0)])
        self.assertEqual(len(pod_security.fixed_id_problems(p)), 1)


class PodSpecsTest(unittest.TestCase):
    def test_kinds(self):
        spec = pod()
        self.assertEqual(pod_security.pod_specs(deployment(spec)), [spec])
        self.assertEqual(pod_security.pod_specs({"kind": "Pod", "spec": spec}), [spec])
        cron = {"kind": "CronJob", "spec": {"jobTemplate": {"spec": {"template": {"spec": spec}}}}}
        self.assertEqual(pod_security.pod_specs(cron), [spec])
        self.assertEqual(pod_security.pod_specs({"kind": "Service", "spec": {}}), [])


class CommandTest(unittest.TestCase):
    def run_command(self, docs, mode):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "r.yaml")
            with open(path, "w", encoding="utf-8") as f:
                yaml.safe_dump_all(docs, f)
            before = margo_check.failures
            with redirect_stdout(io.StringIO()) as out:
                margo_check.cmd_pod_security(path, mode)
            return margo_check.failures - before, out.getvalue()

    def test_clean_render_passes_in_both_modes(self):
        docs = [deployment(pod()), {"kind": "Service", "metadata": {"name": "s"}, "spec": {}}]
        self.assertEqual(self.run_command(docs, "plain")[0], 0)
        self.assertEqual(self.run_command(docs, "openshift")[0], 0)

    def test_ids_pass_the_plain_mode_and_fail_the_openshift_mode(self):
        spec = pod()
        spec["securityContext"].update(runAsUser=65532, runAsGroup=65532, fsGroup=65532)
        self.assertEqual(self.run_command([deployment(spec)], "plain")[0], 0)
        count, out = self.run_command([deployment(spec)], "openshift")
        self.assertEqual(count, 3)
        self.assertIn("fsGroup", out)

    def test_restricted_violation_fails(self):
        self.assertEqual(self.run_command([deployment(pod(containers=[container(privileged=True)]))], "plain")[0], 1)

    def test_render_without_pod_fails(self):
        self.assertEqual(self.run_command([{"kind": "Service", "metadata": {"name": "s"}, "spec": {}}], "plain")[0], 1)

    def test_unknown_mode_fails(self):
        self.assertEqual(self.run_command([deployment(pod())], "bogus")[0], 1)


@unittest.skipUnless(shutil.which("helm"), "helm is not installed; scripts/check.sh runs the same check on every chart")
class LocalChartsTest(unittest.TestCase):
    """The charts of this repository without dependencies, rendered for real."""

    CHARTS = ("helm-mosquitto", "helm-telegraf", "helm-traefik")

    def render(self, chart, *extra):
        res = subprocess.run(["helm", "template", "t", os.path.join(REPO, chart, "chart"), "-n", "ns", *extra],
                             capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stderr)
        return [d for d in yaml.safe_load_all(res.stdout) if isinstance(d, dict)]

    def pods(self, docs):
        return [p for d in docs for p in pod_security.pod_specs(d)]

    def test_openshift_render_sets_no_ids(self):
        for chart in self.CHARTS:
            pods = self.pods(self.render(chart, "--api-versions", "security.openshift.io/v1"))
            self.assertTrue(pods, chart)
            for p in pods:
                self.assertEqual(pod_security.fixed_id_problems(p), [], chart)
                self.assertEqual(pod_security.restricted_problems(p), [], chart)

    def test_plain_render_sets_non_root_ids(self):
        for chart in self.CHARTS:
            for p in self.pods(self.render(chart)):
                self.assertIsInstance(p["securityContext"].get("runAsUser"), int, chart)
                self.assertNotEqual(p["securityContext"]["runAsUser"], 0, chart)
                self.assertEqual(pod_security.restricted_problems(p), [], chart)

    def test_override_wins_over_detection(self):
        pods = self.pods(self.render("helm-mosquitto", "--api-versions", "security.openshift.io/v1", "--set", "openshift=false"))
        self.assertEqual(pods[0]["securityContext"]["runAsUser"], 1883)
        pods = self.pods(self.render("helm-mosquitto", "--set", "openshift=true"))
        self.assertNotIn("runAsUser", pods[0]["securityContext"])

    def test_bad_override_fails(self):
        res = subprocess.run(["helm", "template", "t", os.path.join(REPO, "helm-traefik", "chart"), "--set", "openshift=maybe"],
                             capture_output=True, text=True)
        self.assertNotEqual(res.returncode, 0)

    def test_password_file_init_container_on_openshift(self):
        docs = self.render("helm-mosquitto", "--api-versions", "security.openshift.io/v1", "--set", "auth.existingSecret=users")
        pods = self.pods(docs)
        self.assertEqual(len(pods[0]["initContainers"]), 1)
        self.assertEqual(pod_security.fixed_id_problems(pods[0]), [])
        self.assertEqual(pod_security.restricted_problems(pods[0]), [])


if __name__ == "__main__":
    unittest.main()

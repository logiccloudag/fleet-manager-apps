"""Unit tests of the rc3 rules in scripts/lib/margo_check.py (FM-1839). Run: python3 -m unittest discover -s scripts/tests"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lib"))

import margo_check  # noqa: E402


CPU = {"key": "margo.org/resource/cpu", "property": "/cpus", "operator": "ContainsAny",
       "itemSelector": {"matchExpressions": [
           {"property": "/architecture", "operator": "In", "values": ["amd64", "arm64"]}]}}
MEMORY = {"key": "margo.org/resource/memory", "property": "/available", "operator": "GtEq", "values": [0.25]}
STORAGE = {"key": "margo.org/resource/storage", "property": "/available", "operator": "GtEq", "values": [0.0625]}


def constraints(*expressions):
    return [{"matchExpressions": [dict(e) for e in expressions]}]


def failures_of(profile):
    before = margo_check.failures
    margo_check.check_profile_constraints(profile, "p")
    return margo_check.failures - before


def violations(value):
    return failures_of({"key": margo_check.PR4_HELM_KEY, "placementConstraints": value})


def expression_violations(**overrides):
    expr = {"key": "k", "property": "/x", "operator": "GtEq", "values": [1]}
    expr.update(overrides)
    return [v for v in margo_check.check_placement_constraints(constraints(expr))]


class PlacementConstraintsTest(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(violations(constraints(CPU, MEMORY, STORAGE)), 0)

    def test_type_profile_is_rejected(self):
        self.assertEqual(failures_of({"type": "helm"}), 1)

    def test_device_constraints_profile_is_rejected(self):
        profile = {"key": margo_check.PR4_HELM_KEY, "deviceConstraints": {"capacityRequirements": {"memory": "1Gi"}}}
        self.assertEqual(failures_of(profile), 1)

    def test_required_resources_is_rejected(self):
        self.assertEqual(failures_of({"key": margo_check.PR4_HELM_KEY, "requiredResources": {}}), 1)

    def test_not_a_list(self):
        self.assertEqual(violations({"matchExpressions": []}), 1)

    def test_rule_set_needs_match_expressions(self):
        self.assertEqual(violations([{}]), 1)

    def test_key_is_required(self):
        self.assertEqual(len(expression_violations(key="")), 1)

    def test_operator_must_be_known(self):
        self.assertEqual(len(expression_violations(operator="Equals")), 1)

    def test_property_is_required_for_gteq(self):
        expr = {"key": "k", "operator": "GtEq", "values": [1]}
        self.assertEqual(len(margo_check.check_placement_constraints(constraints(expr))), 1)

    def test_property_must_be_json_pointer(self):
        self.assertEqual(len(expression_violations(property="available")), 1)
        self.assertEqual(len(expression_violations(property="/a~2")), 1)

    def test_values_are_required(self):
        expr = {"key": "k", "property": "/x", "operator": "In"}
        self.assertEqual(len(margo_check.check_placement_constraints(constraints(expr))), 1)

    def test_values_must_be_omitted_for_exists(self):
        self.assertEqual(len(expression_violations(operator="Exists", values=[1])), 1)

    def test_numeric_operator_needs_one_number(self):
        self.assertEqual(len(expression_violations(values=[1, 2])), 1)
        self.assertEqual(len(expression_violations(values=["big"])), 1)

    def test_in_needs_values_of_one_type(self):
        self.assertEqual(len(expression_violations(operator="In", values=[])), 1)
        self.assertEqual(len(expression_violations(operator="In", values=["a", 1])), 1)
        self.assertEqual(len(expression_violations(operator="In", values=[True, False])), 1)
        self.assertEqual(len(expression_violations(operator="In", values=["a", "b"])), 0)

    def test_contains_any_needs_item_selector(self):
        expr = {"key": "k", "property": "/x", "operator": "ContainsAny"}
        self.assertEqual(len(margo_check.check_placement_constraints(constraints(expr))), 1)

    def test_contains_any_forbids_values(self):
        expr = dict(CPU, values=["a"])
        self.assertEqual(len(margo_check.check_placement_constraints(constraints(expr))), 1)

    def test_item_selector_rules(self):
        bad = dict(CPU, itemSelector={"matchExpressions": []})
        self.assertEqual(len(margo_check.check_placement_constraints(constraints(bad))), 1)
        bad = dict(CPU, itemSelector={"matchExpressions": [{"operator": "In"}]})
        self.assertEqual(len(margo_check.check_placement_constraints(constraints(bad))), 1)
        bad = dict(CPU, itemSelector={"matchExpressions": [{"property": "/a", "operator": "Nope"}]})
        self.assertEqual(len(margo_check.check_placement_constraints(constraints(bad))), 1)


class ProfileTypeTest(unittest.TestCase):
    def test_from_key(self):
        self.assertEqual(margo_check.profile_type({"key": "margo.org/deployment/helm"}), "helm")
        self.assertEqual(margo_check.profile_type({"key": "margo.org/deployment/compose"}), "compose")
        self.assertIsNone(margo_check.profile_type({"type": "helm"}))
        self.assertIsNone(margo_check.profile_type({"key": "vendor/x"}))

    def test_architectures_come_from_the_cpu_item_selector(self):
        profile = {"placementConstraints": constraints(CPU, MEMORY)}
        self.assertEqual(margo_check.profile_architectures(profile), ["amd64", "arm64"])
        self.assertEqual(margo_check.profile_architectures({}), [])

    def test_components_of_uses_the_key(self):
        doc = {"deploymentProfiles": [
            {"key": margo_check.PR4_HELM_KEY, "components": [{"name": "a"}]},
            {"key": margo_check.PR4_COMPOSE_KEY, "components": [{"name": "b"}]}]}
        self.assertEqual(margo_check.components_of(doc, "compose"), ["b"])


class Rc2ShapeTest(unittest.TestCase):
    def test_copy_for_bart(self):
        doc = {"apiVersion": "v1", "deploymentProfiles": [
            {"key": margo_check.PR4_HELM_KEY, "placementConstraints": constraints(
                CPU, MEMORY, dict(STORAGE, values=[1]))}]}
        margo_check.to_rc2_shape(doc)
        profile = doc["deploymentProfiles"][0]
        self.assertEqual(doc["kind"], "ApplicationDescription")
        self.assertEqual(doc["apiVersion"], "margo/v1alpha1")
        self.assertEqual(profile["type"], "helm")
        self.assertEqual(profile["requiredResources"], {
            "cpu": {"cores": margo_check.BART_PLACEHOLDER_CORES, "architectures": ["amd64", "arm64"]},
            "memory": "256Mi", "storage": "1024Mi"})
        self.assertNotIn("placementConstraints", profile)
        self.assertNotIn("key", profile)


if __name__ == "__main__":
    unittest.main()


class ComposeImageTest(unittest.TestCase):
    """A compose image is <registry>/<name>:<tag>, never tag@digest: the FLECS
    agent rejects that form with Docker 400 "invalid reference format"."""

    REGISTRY = "ghcr.io/logiccloudag/margo-images"
    REFS = {("influxdb", "2.9.1-alpine", "sha256:" + "a" * 64): "docker.io/library/influxdb"}

    def failed(self, image):
        before = margo_check.failures
        margo_check.check_compose_images("svc", [image], self.REFS, self.REGISTRY)
        return margo_check.failures - before

    def test_tag_only_is_accepted(self):
        self.assertEqual(self.failed(f"{self.REGISTRY}/influxdb:2.9.1-alpine"), 0)

    def test_tag_and_digest_is_rejected(self):
        self.assertEqual(self.failed(f"{self.REGISTRY}/influxdb:2.9.1-alpine@sha256:{'a' * 64}"), 1)

    def test_digest_only_is_rejected(self):
        self.assertEqual(self.failed(f"{self.REGISTRY}/influxdb@sha256:{'a' * 64}"), 1)

    def test_unpinned_tag_is_rejected(self):
        self.assertEqual(self.failed(f"{self.REGISTRY}/influxdb:2.9.0-alpine"), 1)

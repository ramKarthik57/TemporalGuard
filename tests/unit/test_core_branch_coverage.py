from __future__ import annotations
import json
import pytest
from pathlib import Path
from temporalguard.parser.schema_validator import SchemaValidator, ManifestValidationError
from temporalguard.parser.feature_detector import FeatureDetector, UnsupportedFeatureError
from temporalguard.parser.normalizer import PolicyNormalizer
from temporalguard.semantics.selectors import matches_selector
from temporalguard.semantics.policy_rules import peer_matches, port_matches
from temporalguard.models.namespace import Namespace
from temporalguard.models.pod import Pod
from temporalguard.models.policy import (
    LabelSelector,
    LabelSelectorRequirement,
    NetworkPolicyPeer,
    NetworkPolicyPort,
)
from temporalguard.reporting.evidence_loader import EvidenceLoader
from temporalguard.reporting.figure_exporter import FigureExporter
from temporalguard.reporting.graph_export import GraphExporter
from temporalguard.reporting.json_report import JsonReportGenerator
from temporalguard.cli import main as cli_main


def test_schema_validator_all_error_branches():
    with pytest.raises(ManifestValidationError):
        SchemaValidator.validate_policy_document("not-a-dict")  # type: ignore
    with pytest.raises(ManifestValidationError):
        SchemaValidator.validate_policy_document({})
    with pytest.raises(ManifestValidationError):
        SchemaValidator.validate_policy_document({"metadata": {}})
    with pytest.raises(ManifestValidationError):
        SchemaValidator.validate_policy_document({"metadata": {"name": "   "}})
    with pytest.raises(ManifestValidationError):
        SchemaValidator.validate_policy_document({"metadata": {"name": "p1"}})
    with pytest.raises(ManifestValidationError):
        SchemaValidator.validate_policy_document({"metadata": {"name": "p1"}, "spec": {"podSelector": "bad"}})
    with pytest.raises(ManifestValidationError):
        SchemaValidator.validate_policy_document({"metadata": {"name": "p1"}, "spec": {"policyTypes": "Ingress"}})
    with pytest.raises(ManifestValidationError):
        SchemaValidator.validate_policy_document({"metadata": {"name": "p1"}, "spec": {"policyTypes": ["Bogus"]}})
    with pytest.raises(ManifestValidationError):
        SchemaValidator.validate_policy_document({"metadata": {"name": "p1"}, "spec": {"ingress": "bad"}})
    with pytest.raises(ManifestValidationError):
        SchemaValidator.validate_policy_document({"metadata": {"name": "p1"}, "spec": {"ingress": ["bad"]}})
    with pytest.raises(ManifestValidationError):
        SchemaValidator.validate_policy_document({"metadata": {"name": "p1"}, "spec": {"egress": "bad"}})
    with pytest.raises(ManifestValidationError):
        SchemaValidator.validate_policy_document({"metadata": {"name": "p1"}, "spec": {"egress": ["bad"]}})


def test_feature_detector_all_error_branches():
    with pytest.raises(UnsupportedFeatureError):
        FeatureDetector.inspect_document({"apiVersion": "v1", "kind": "NetworkPolicy"})
    with pytest.raises(UnsupportedFeatureError):
        FeatureDetector.inspect_document({"apiVersion": "networking.k8s.io/v1", "kind": "CiliumNetworkPolicy"})
    # Unsupported SCTP protocol
    with pytest.raises(UnsupportedFeatureError):
        FeatureDetector.inspect_document({
            "apiVersion": "networking.k8s.io/v1",
            "kind": "NetworkPolicy",
            "spec": {"ingress": [{"ports": [{"port": 80, "protocol": "SCTP"}]}]},
        })
    # Unsupported egress ipBlock
    with pytest.raises(UnsupportedFeatureError):
        FeatureDetector.inspect_document({
            "apiVersion": "networking.k8s.io/v1",
            "kind": "NetworkPolicy",
            "spec": {"egress": [{"to": [{"ipBlock": {"cidr": "0.0.0.0/0"}}]}]},
        })


def test_selectors_and_policy_rules_branches():
    # MatchLabels miss
    sel_ml = LabelSelector(match_labels=(("app", "web"),))
    assert matches_selector(sel_ml, {"app": "api"}) is False

    # MatchExpressions: In miss, NotIn miss, Exists miss, DoesNotExist miss, Unknown op
    assert matches_selector(LabelSelector(match_expressions=(LabelSelectorRequirement("k", "In", ("a",)),)), {"k": "b"}) is False
    assert matches_selector(LabelSelector(match_expressions=(LabelSelectorRequirement("k", "NotIn", ("a",)),)), {"k": "a"}) is False
    assert matches_selector(LabelSelector(match_expressions=(LabelSelectorRequirement("k", "Exists", ()),)), {}) is False
    assert matches_selector(LabelSelector(match_expressions=(LabelSelectorRequirement("k", "DoesNotExist", ()),)), {"k": "a"}) is False
    with pytest.raises(ValueError):
        matches_selector(LabelSelector(match_expressions=(LabelSelectorRequirement("k", "BogusOp", ()),)), {"k": "a"})

    # peer_matches: missing namespace in all_namespaces
    pod = Pod.create("p1", "ghost-ns", {"app": "web"})
    peer_ns_and_pod = NetworkPolicyPeer(
        pod_selector=LabelSelector.create({"app": "web"}),
        namespace_selector=LabelSelector.create({"env": "prod"}),
    )
    assert peer_matches(peer_ns_and_pod, pod, "default", {}) is False
    peer_ns_only = NetworkPolicyPeer(namespace_selector=LabelSelector.create({"env": "prod"}))
    assert peer_matches(peer_ns_only, pod, "default", {}) is False
    assert peer_matches(peer_ns_only, pod, "default", {"ghost-ns": Namespace.create("ghost-ns", {"env": "prod"})}) is True
    # Case: pod_selector in different namespace
    assert peer_matches(NetworkPolicyPeer(pod_selector=LabelSelector.create({"app": "web"})), pod, "default", {}) is False
    # Case: protocol mismatch in port_matches
    assert port_matches(NetworkPolicyPort(port=80, protocol="TCP"), 80, "UDP") is False


def test_reporting_and_cli_commands(tmp_path, monkeypatch):
    import sys
    # EvidenceLoader
    loader = EvidenceLoader(Path("."))
    conformance = loader.load_conformance_matrix()
    assert conformance is not None
    trials = loader.load_trial_summaries()
    assert trials is not None
    planner_df = loader.load_planner_benchmarks()
    assert planner_df is not None
    assert loader.load_verifier_benchmarks() is not None

    # FigureExporter (safe non-destructive run into tmp_path)
    fe = FigureExporter(tmp_path)
    p1 = fe.plot_conformance_summary(conformance)
    p2 = fe.plot_probe_sampling_jitter(trials)
    p3 = fe.plot_planner_runtime(planner_df)
    for p in (p1, p2, p3):
        assert Path(p).exists()

    # CLI normalize and verify commands on s31
    monkeypatch.setattr(sys, "argv", ["temporalguard", "normalize", "scenarios/s31/initial.yaml"])
    with pytest.raises(SystemExit) as exc_norm:
        cli_main()
    assert exc_norm.value.code == 0

    report_out = tmp_path / "s31_verify.json"
    monkeypatch.setattr(sys, "argv", ["temporalguard", "verify", "--scenario", "scenarios/s31", "--model", "m2", "--algorithm", "env-joint", "--output", str(report_out)])
    with pytest.raises(SystemExit) as exc_ver:
        cli_main()
    assert exc_ver.value.code in (0, 2, 3)
    assert report_out.exists()

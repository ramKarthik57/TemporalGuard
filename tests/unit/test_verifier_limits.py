from __future__ import annotations
import pytest
from temporalguard.models import (
    Namespace,
    Pod,
    PolicyIdentity,
    PolicyVersion,
    LabelSelector,
    NetworkPolicyIngressRule,
    NetworkPolicyPeer,
    NetworkPolicyPort,
    PolicyOperation,
    PolicyOperationType,
    SecurityInvariant,
    SecurityInvariantSet,
    VerificationStatus,
)
from temporalguard.transitions import ModelM1
from temporalguard.verification import ExactVerifier, CounterexampleReplayer


def test_safe_scenario_execution():
    ns = Namespace.create("default")
    namespaces = {"default": ns}
    web = Pod.create("web", "default", {"app": "web"})
    api = Pod.create("api", "default", {"app": "api"})

    pol_id = PolicyIdentity("default", "allow-web")
    v1 = PolicyVersion.create(
        identity=pol_id,
        version_id="v1",
        pod_selector=LabelSelector.create({"app": "api"}),
        policy_types=["Ingress"],
        ingress_rules=[
            NetworkPolicyIngressRule.create(
                from_peers=[NetworkPolicyPeer.create(pod_selector=LabelSelector.create({"app": "web"}))],
                ports=[NetworkPolicyPort.create("TCP", 80)],
            )
        ],
    )
    v2 = PolicyVersion.create(
        identity=pol_id,
        version_id="v2",
        pod_selector=LabelSelector.create({"app": "api"}),
        policy_types=["Ingress"],
        ingress_rules=[
            NetworkPolicyIngressRule.create(
                from_peers=[NetworkPolicyPeer.create(pod_selector=LabelSelector.create({"app": "web"}))],
                ports=[NetworkPolicyPort.create("TCP", 80), NetworkPolicyPort.create("TCP", 443)],
            )
        ],
    )
    ops = [PolicyOperation(1, PolicyOperationType.REPLACE, pol_id, v2)]

    inv = SecurityInvariant.create(
        invariant_id="AVAIL-001",
        inv_type="required-connectivity",
        source_pod_selector=LabelSelector.create({"app": "web"}),
        dest_pod_selector=LabelSelector.create({"app": "api"}),
        ports=[80],
    )
    inv_set = SecurityInvariantSet.create("safe-invs", [inv])

    m1 = ModelM1(initial_policies=[v1], operations=ops, pods=[web, api])
    verifier = ExactVerifier(m1, inv_set, [web, api], namespaces)
    result = verifier.verify()

    assert result.status == VerificationStatus.SAFE_WITHIN_MODEL
    assert result.is_safe is True
    assert result.metrics.states_discovered >= 1


def test_unsafe_scenario_and_counterexample_replay():
    ns = Namespace.create("default")
    namespaces = {"default": ns}
    web = Pod.create("web", "default", {"role": "web"})
    db = Pod.create("db", "default", {"role": "db"})

    pol_id = PolicyIdentity("default", "db-pol")
    v1 = PolicyVersion.create(
        identity=pol_id,
        version_id="v1",
        pod_selector=LabelSelector.create({"role": "db"}),
        policy_types=["Ingress"],
        ingress_rules=[NetworkPolicyIngressRule.create(from_peers=[NetworkPolicyPeer.create(pod_selector=LabelSelector.create({"role": "api"}))])],
    )
    ops = [PolicyOperation(1, PolicyOperationType.DELETE, pol_id, None)]

    inv = SecurityInvariant.create(
        invariant_id="SEC-001",
        inv_type="forbidden-connectivity",
        source_pod_selector=LabelSelector.create({"role": "web"}),
        dest_pod_selector=LabelSelector.create({"role": "db"}),
        ports=[5432],
    )
    inv_set = SecurityInvariantSet.create("test-invs", [inv])

    m1 = ModelM1(initial_policies=[v1], operations=ops, pods=[web, db])
    verifier = ExactVerifier(m1, inv_set, [web, db], namespaces)
    result = verifier.verify()

    assert result.status == VerificationStatus.UNSAFE_WITHIN_MODEL
    assert result.is_unsafe is True
    assert result.counterexample is not None

    valid, msg = CounterexampleReplayer.replay_trace(result.counterexample, m1, [web, db], namespaces, inv_set)
    assert valid is True, msg


def test_resource_limit_returns_unknown_never_safe():
    ns = Namespace.create("default")
    namespaces = {"default": ns}
    web = Pod.create("web", "default", {"app": "web"})
    api = Pod.create("api", "default", {"app": "api"})

    pol_id = PolicyIdentity("default", "p1")
    v1 = PolicyVersion.create(
        pol_id,
        "v1",
        LabelSelector.create({"app": "api"}),
        ["Ingress"],
        ingress_rules=[NetworkPolicyIngressRule.create(from_peers=[NetworkPolicyPeer.create(pod_selector=LabelSelector.create({"app": "web"}))])],
    )
    v2 = PolicyVersion.create(
        pol_id,
        "v2",
        LabelSelector.create({"app": "api"}),
        ["Ingress"],
        ingress_rules=[NetworkPolicyIngressRule.create(from_peers=[NetworkPolicyPeer.create(pod_selector=LabelSelector.create({"app": "web"}))])],
    )
    ops = [PolicyOperation(1, PolicyOperationType.REPLACE, pol_id, v2)]

    inv = SecurityInvariant.create("AVAIL-001", "required-connectivity", source_pod_selector=LabelSelector.create({"app": "web"}), dest_pod_selector=LabelSelector.create({"app": "api"}))
    inv_set = SecurityInvariantSet.create("invs", [inv])

    m1 = ModelM1([v1], ops, [web, api])
    verifier = ExactVerifier(m1, inv_set, [web, api], namespaces, max_states=1)
    result = verifier.verify()

    assert result.status == VerificationStatus.UNKNOWN
    assert result.is_safe is False
    assert result.reason == "STATE_LIMIT_EXCEEDED"


def test_transition_limit_returns_unknown():
    ns = Namespace.create("default")
    namespaces = {"default": ns}
    web = Pod.create("web", "default", {"app": "web"})
    api = Pod.create("api", "default", {"app": "api"})

    p1 = PolicyIdentity("default", "p1")
    p2 = PolicyIdentity("default", "p2")
    rule = NetworkPolicyIngressRule.create(from_peers=[NetworkPolicyPeer.create(pod_selector=LabelSelector.create({"app": "web"}))])
    v1 = PolicyVersion.create(p1, "v1", LabelSelector.create({"app": "api"}), ["Ingress"], ingress_rules=[rule])
    v2 = PolicyVersion.create(p2, "v1", LabelSelector.create({"app": "api"}), ["Ingress"], ingress_rules=[rule])
    ops = [
        PolicyOperation(1, PolicyOperationType.CREATE, p1, v1),
        PolicyOperation(2, PolicyOperationType.CREATE, p2, v2),
    ]
    inv = SecurityInvariant.create("AVAIL-001", "required-connectivity", source_pod_selector=LabelSelector.create({"app": "web"}), dest_pod_selector=LabelSelector.create({"app": "api"}))
    inv_set = SecurityInvariantSet.create("invs", [inv])

    m1 = ModelM1([], ops, [web, api])
    # max_transitions=1 causes search to halt early
    verifier = ExactVerifier(m1, inv_set, [web, api], namespaces, max_transitions=1)
    result = verifier.verify()
    assert result.status == VerificationStatus.UNKNOWN
    assert result.metrics.state_limit_triggered is True


def test_negative_resource_limit_rejected():
    ns = Namespace.create("default")
    namespaces = {"default": ns}
    web = Pod.create("web", "default", {"app": "web"})
    m1 = ModelM1([], [], [web])
    inv_set = SecurityInvariantSet.create("invs", [])

    verifier = ExactVerifier(m1, inv_set, [web], namespaces, max_states=-1)
    result = verifier.verify()
    assert result.status == VerificationStatus.INVALID_INPUT
    assert result.reason == "NEGATIVE_RESOURCE_LIMIT"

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
from temporalguard.transitions import ModelM2
from temporalguard.verification import (
    ExactVerifier,
    PartialOrderVerifier,
    HybridVerifier,
    CounterexampleReplayer,
)


def _setup_pods_and_ns():
    ns = Namespace.create("default")
    web = Pod.create("web", "default", {"app": "web"})
    api = Pod.create("api", "default", {"app": "api"})
    db = Pod.create("db", "default", {"app": "db"})
    return [web, api, db], {"default": ns}


def test_por_adversarial_same_resource_and_first_last_isolating():
    """
    Validates POR, IPOR, and Hybrid on:
    1. Same-resource operations (REPLACE/DELETE on same policy)
    2. First isolating policy creation
    3. Last isolating policy deletion
    4. Commuting actions with intermediate violations
    """
    pods, ns_map = _setup_pods_and_ns()
    p1 = PolicyIdentity("default", "p1")
    p2 = PolicyIdentity("default", "p2")

    allow_web = NetworkPolicyIngressRule.create(
        from_peers=[NetworkPolicyPeer.create(pod_selector=LabelSelector.create({"app": "web"}))],
        ports=[NetworkPolicyPort.create("TCP", 80)],
    )
    v1_allow = PolicyVersion.create(p1, "v1", LabelSelector.create({"app": "api"}), ["Ingress"], ingress_rules=[allow_web])
    v1_deny = PolicyVersion.create(p1, "v2", LabelSelector.create({"app": "api"}), ["Ingress"], ingress_rules=())
    v2_allow = PolicyVersion.create(p2, "v1", LabelSelector.create({"app": "api"}), ["Ingress"], ingress_rules=[allow_web])

    inv_forbid = SecurityInvariant.create(
        "SEC-1", "forbidden-connectivity",
        source_pod_selector=LabelSelector.create({"app": "web"}),
        dest_pod_selector=LabelSelector.create({"app": "api"}),
        ports=(80,),
    )
    inv_req = SecurityInvariant.create(
        "AVAIL-1", "required-connectivity",
        source_pod_selector=LabelSelector.create({"app": "web"}),
        dest_pod_selector=LabelSelector.create({"app": "api"}),
        ports=(80,),
    )

    # Case A: First isolating policy creation (initially allowed -> becomes denied)
    op_first_iso = PolicyOperation(1, PolicyOperationType.CREATE, p1, v1_deny)
    m2_a = ModelM2([], [op_first_iso], pods)
    inv_set_a = SecurityInvariantSet.create("a", [inv_forbid])
    for v_cls in (ExactVerifier, PartialOrderVerifier, HybridVerifier):
        res = v_cls(m2_a, inv_set_a, pods, ns_map).verify()
        assert res.status == VerificationStatus.UNSAFE_WITHIN_MODEL
        ok, _ = CounterexampleReplayer.replay_trace(res.counterexample, m2_a, pods, ns_map, inv_set_a)
        assert ok

    # Case B: Last isolating policy deletion (initially denied -> becomes allowed)
    op_last_del = PolicyOperation(1, PolicyOperationType.DELETE, p1, None)
    m2_b = ModelM2([v1_deny], [op_last_del], pods)
    for v_cls in (ExactVerifier, PartialOrderVerifier, HybridVerifier):
        res = v_cls(m2_b, inv_set_a, pods, ns_map).verify()
        assert res.status == VerificationStatus.UNSAFE_WITHIN_MODEL
        ok, _ = CounterexampleReplayer.replay_trace(res.counterexample, m2_b, pods, ns_map, inv_set_a)
        assert ok

    # Case C: Same-resource REPLACE that removes isolation from api (initially denied, replaced with selector for other pod)
    v1_other = PolicyVersion.create(p1, "v_other", LabelSelector.create({"app": "other"}), ["Ingress"], ingress_rules=())
    op_rep = PolicyOperation(1, PolicyOperationType.REPLACE, p1, v1_other)
    op_unrel = PolicyOperation(2, PolicyOperationType.CREATE, p2, v2_allow)
    m2_c = ModelM2([v1_deny], [op_rep, op_unrel], pods)
    res_exact = ExactVerifier(m2_c, inv_set_a, pods, ns_map).verify()
    res_por = PartialOrderVerifier(m2_c, inv_set_a, pods, ns_map, use_invariant_visibility=False).verify()
    res_ipor = PartialOrderVerifier(m2_c, inv_set_a, pods, ns_map, use_invariant_visibility=True).verify()
    res_hyb = HybridVerifier(m2_c, inv_set_a, pods, ns_map).verify()
    assert res_exact.status == res_por.status == res_ipor.status == res_hyb.status == VerificationStatus.UNSAFE_WITHIN_MODEL

    # Case D: Disabled action becoming enabled later + future dependency on same policy
    op1 = PolicyOperation(1, PolicyOperationType.CREATE, p1, v1_allow)
    op2 = PolicyOperation(2, PolicyOperationType.REPLACE, p1, v1_deny, depends_on=(1,))
    op3 = PolicyOperation(3, PolicyOperationType.CREATE, p2, v2_allow)
    m2_d = ModelM2([], [op1, op2, op3], pods)
    inv_set_req = SecurityInvariantSet.create("req", [inv_req])
    res_exact_d = ExactVerifier(m2_d, inv_set_req, pods, ns_map).verify()
    res_por_d = PartialOrderVerifier(m2_d, inv_set_req, pods, ns_map, use_invariant_visibility=False).verify()
    res_ipor_d = PartialOrderVerifier(m2_d, inv_set_req, pods, ns_map, use_invariant_visibility=True).verify()
    res_hyb_d = HybridVerifier(m2_d, inv_set_req, pods, ns_map).verify()
    assert res_exact_d.status == res_por_d.status == res_ipor_d.status == res_hyb_d.status

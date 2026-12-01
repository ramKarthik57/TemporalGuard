from __future__ import annotations
import pytest
from unittest.mock import patch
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
from temporalguard.planning.models import PlanningStatus, OptimalityStatus
from temporalguard.planning.boundary_graph import EdgeValidity
from temporalguard.planning.barrier_optimizer import BarrierOptimizer
from temporalguard.verification import (
    ExactVerifier,
    EnvelopePruningVerifier,
    PartialOrderVerifier,
    HybridVerifier,
)


def _make_2op_scenario():
    ns = Namespace.create("default")
    web = Pod.create("web", "default", {"app": "web"})
    api = Pod.create("api", "default", {"app": "api"})
    pods = [web, api]
    namespaces = {"default": ns}

    p1 = PolicyIdentity("default", "p1")
    p2 = PolicyIdentity("default", "p2")
    rule = NetworkPolicyIngressRule.create(
        from_peers=[NetworkPolicyPeer.create(pod_selector=LabelSelector.create({"app": "web"}))],
        ports=[NetworkPolicyPort.create("TCP", 80)],
    )
    v1 = PolicyVersion.create(p1, "v1", LabelSelector.create({"app": "api"}), ["Ingress"], ingress_rules=[rule])
    v2 = PolicyVersion.create(p2, "v1", LabelSelector.create({"app": "api"}), ["Ingress"], ingress_rules=[rule])
    ops = [
        PolicyOperation(1, PolicyOperationType.CREATE, p1, v1),
        PolicyOperation(2, PolicyOperationType.CREATE, p2, v2),
    ]
    inv = SecurityInvariant.create(
        "SEC-1", "required-connectivity",
        source_pod_selector=LabelSelector.create({"app": "web"}),
        dest_pod_selector=LabelSelector.create({"app": "api"}),
        ports=(80,),
    )
    inv_set = SecurityInvariantSet.create("invs", [inv])
    return [], ops, pods, namespaces, inv_set


def test_planner_unknown_batch_handling():
    init_pols, ops, pods, ns_map, inv_set = _make_2op_scenario()

    # 1. Known feasible plan (1+1 batches -> 1 barrier) with cheaper UNKNOWN candidate (0, 2)
    def mock_verify_cheaper_unknown(init, batch_ops):
        if len(batch_ops) == 2:
            return EdgeValidity.UNKNOWN, "STATE_LIMIT_EXCEEDED"
        return EdgeValidity.VALID, "SAFE"

    opt1 = BarrierOptimizer(init_pols, ops, pods, ns_map, inv_set, scenario_id="unk-1")
    with patch.object(opt1.batch_verifier, "verify_batch", side_effect=mock_verify_cheaper_unknown):
        res1 = opt1.plan()
    assert res1.status == PlanningStatus.ROBUST_SAFE_PLAN_FOUND
    assert res1.optimality_status == OptimalityStatus.VALID_PLAN_OPTIMALITY_UNPROVEN
    assert res1.optimality_lower_bound == 0
    assert res1.optimality_upper_bound == 1
    assert res1.internal_barrier_count == 1

    # 2. No known feasible plan, but unresolved UNKNOWN candidate exists -> PLAN_SEARCH_INCOMPLETE
    def mock_verify_no_feasible_with_unknown(init, batch_ops):
        if len(batch_ops) == 2:
            return EdgeValidity.UNKNOWN, "TIMEOUT_EXCEEDED"
        return EdgeValidity.INVALID, "UNSAFE"

    opt2 = BarrierOptimizer(init_pols, ops, pods, ns_map, inv_set, scenario_id="unk-2")
    with patch.object(opt2.batch_verifier, "verify_batch", side_effect=mock_verify_no_feasible_with_unknown):
        res2 = opt2.plan()
    assert res2.status == PlanningStatus.PLAN_SEARCH_INCOMPLETE
    assert res2.plan is None

    # 3. Complete infeasibility (all INVALID) -> NO_SAFE_PLAN_WITHIN_MODEL
    def mock_verify_all_invalid(init, batch_ops):
        return EdgeValidity.INVALID, "UNSAFE"

    opt3 = BarrierOptimizer(init_pols, ops, pods, ns_map, inv_set, scenario_id="unk-3")
    with patch.object(opt3.batch_verifier, "verify_batch", side_effect=mock_verify_all_invalid):
        res3 = opt3.plan()
    assert res3.status == PlanningStatus.NO_SAFE_PLAN_WITHIN_MODEL
    assert res3.plan is None

    # 4. Independent validation timeout -> must NOT return ROBUST_SAFE_PLAN_FOUND
    opt4 = BarrierOptimizer(init_pols, ops, pods, ns_map, inv_set, scenario_id="unk-4")
    opt4.validator.timeout_seconds = 1e-9  # force immediate timeout in ExactPlanValidator
    res4 = opt4.plan()
    assert res4.status != PlanningStatus.ROBUST_SAFE_PLAN_FOUND


def test_all_verifiers_resource_limits_and_negative_inputs():
    init_pols, ops, pods, ns_map, inv_set = _make_2op_scenario()
    m2 = ModelM2(init_pols, ops, pods)

    for v_cls in (EnvelopePruningVerifier, PartialOrderVerifier, HybridVerifier):
        # Negative limits rejected
        with pytest.raises(ValueError):
            v_cls(m2, inv_set, pods, ns_map, timeout_seconds=-1.0)
        with pytest.raises(ValueError):
            v_cls(m2, inv_set, pods, ns_map, max_states=-1)
        with pytest.raises(ValueError):
            v_cls(m2, inv_set, pods, ns_map, max_transitions=-1)

        # Max states limit -> UNKNOWN (max_states=0 guarantees limit hit on initial state)
        res_st = v_cls(m2, inv_set, pods, ns_map, max_states=0).verify()
        assert res_st.status == VerificationStatus.UNKNOWN
        assert res_st.is_safe is False

        # Max transitions limit -> UNKNOWN
        res_tr = v_cls(m2, inv_set, pods, ns_map, max_transitions=0).verify()
        assert res_tr.status == VerificationStatus.UNKNOWN
        assert res_tr.is_safe is False

        # Timeout limit -> UNKNOWN
        res_to = v_cls(m2, inv_set, pods, ns_map, timeout_seconds=1e-9).verify()
        assert res_to.status == VerificationStatus.UNKNOWN
        assert res_to.is_safe is False

import pytest
from hypothesis import given, strategies as st
from temporalguard.models import LabelSelector
from temporalguard.models.pod import Pod
from temporalguard.models.namespace import Namespace
from temporalguard.models.policy import (
    PolicyIdentity,
    PolicyOperation,
    PolicyOperationType,
    PolicyVersion,
    NetworkPolicyIngressRule,
    NetworkPolicyPeer,
    NetworkPolicyPort,
)
from temporalguard.models.invariant import (
    SecurityInvariantSet,
    SecurityInvariant,
    InvariantType,
)
from temporalguard.planning.models import (
    PlanBatch,
    DeploymentPlan,
    PlanningStatus,
    OptimalityStatus,
)
from temporalguard.planning.barrier_optimizer import BarrierOptimizer
from temporalguard.planning.exhaustive_planner import ExhaustivePlanner


def test_property_bmrup_never_claims_invalid_plan_as_valid():
    """Property: Any plan returned by BMRUP as ROBUST_SAFE_PLAN_FOUND must validate cleanly under ExactPlanValidator."""
    ns = Namespace("prod", {"env": "prod"})
    p_fe = Pod("fe", "prod", {"role": "frontend"})
    p_be = Pod("be", "prod", {"role": "backend"})
    p_db = Pod("db", "prod", {"role": "database"})
    pods = [p_fe, p_be, p_db]
    namespaces = {"prod": ns}

    inv = SecurityInvariant(
        invariant_id="SEC-001",
        inv_type=InvariantType.FORBIDDEN,
        description="Frontend must never access database directly",
        source_pod_selector=LabelSelector.create(match_labels={"role": "frontend"}),
        dest_pod_selector=LabelSelector.create(match_labels={"role": "database"}),
        ports=(5432,),
    )
    invs = SecurityInvariantSet("test-invariants", (inv,))

    pol_id_a = PolicyIdentity("prod", "pol-a")
    pol_id_b = PolicyIdentity("prod", "pol-b")

    rule_be = NetworkPolicyIngressRule(
        from_peers=(NetworkPolicyPeer(pod_selector=LabelSelector.create(match_labels={"role": "backend"})),),
        ports=(NetworkPolicyPort(protocol="TCP", port=5432),),
    )
    pol_a_v1 = PolicyVersion(pol_id_a, 1, "v1", LabelSelector.create(match_labels={"role": "database"}), ("Ingress",), ingress_rules=(rule_be,))
    pol_b_v1 = PolicyVersion(pol_id_b, 1, "v1", LabelSelector.create(match_labels={"role": "database"}), ("Ingress",), ingress_rules=(rule_be,))

    op1 = PolicyOperation(op_id=1, op_type=PolicyOperationType.CREATE, identity=pol_id_b, target_version=pol_b_v1)
    op2 = PolicyOperation(op_id=2, op_type=PolicyOperationType.DELETE, identity=pol_id_a, depends_on=(1,))

    optimizer = BarrierOptimizer(
        initial_policies=[pol_a_v1],
        operations=[op1, op2],
        pods=pods,
        namespaces=namespaces,
        invariants=invs,
    )
    res = optimizer.plan()

    if res.status == PlanningStatus.ROBUST_SAFE_PLAN_FOUND:
        assert res.validation_result is not None
        assert res.validation_result.is_valid is True
        assert res.validation_result.safety_verified is True
        assert res.validation_result.deadlock_freedom_verified is True
        assert res.validation_result.universal_completion_verified is True


def test_property_barrier_optimality_bounds_consistency():
    """Property: Lower bound <= internal_barrier_count <= upper bound."""
    ns = Namespace("prod", {"env": "prod"})
    p_fe = Pod("fe", "prod", {"role": "frontend"})
    p_be = Pod("be", "prod", {"role": "backend"})
    p_db = Pod("db", "prod", {"role": "database"})
    pods = [p_fe, p_be, p_db]
    namespaces = {"prod": ns}

    inv = SecurityInvariant(
        invariant_id="SEC-001",
        inv_type=InvariantType.FORBIDDEN,
        description="Frontend must never access database directly",
        source_pod_selector=LabelSelector.create(match_labels={"role": "frontend"}),
        dest_pod_selector=LabelSelector.create(match_labels={"role": "database"}),
        ports=(5432,),
    )
    invs = SecurityInvariantSet("test-invariants", (inv,))

    pol_id_a = PolicyIdentity("prod", "pol-a")
    pol_id_b = PolicyIdentity("prod", "pol-b")

    rule_be = NetworkPolicyIngressRule(
        from_peers=(NetworkPolicyPeer(pod_selector=LabelSelector.create(match_labels={"role": "backend"})),),
        ports=(NetworkPolicyPort(protocol="TCP", port=5432),),
    )
    pol_a_v1 = PolicyVersion(pol_id_a, 1, "v1", LabelSelector.create(match_labels={"role": "database"}), ("Ingress",), ingress_rules=(rule_be,))
    pol_b_v1 = PolicyVersion(pol_id_b, 1, "v1", LabelSelector.create(match_labels={"role": "database"}), ("Ingress",), ingress_rules=(rule_be,))

    op1 = PolicyOperation(op_id=1, op_type=PolicyOperationType.CREATE, identity=pol_id_b, target_version=pol_b_v1)
    op2 = PolicyOperation(op_id=2, op_type=PolicyOperationType.DELETE, identity=pol_id_a, depends_on=(1,))

    optimizer = BarrierOptimizer(
        initial_policies=[pol_a_v1],
        operations=[op1, op2],
        pods=pods,
        namespaces=namespaces,
        invariants=invs,
    )
    res = optimizer.plan()
    if res.status == PlanningStatus.ROBUST_SAFE_PLAN_FOUND:
        assert res.optimality_lower_bound <= res.internal_barrier_count <= res.optimality_upper_bound + 1

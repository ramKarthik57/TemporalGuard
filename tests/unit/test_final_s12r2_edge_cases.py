from __future__ import annotations
import pytest
from unittest.mock import patch
from temporalguard.models import (
    Namespace,
    Pod,
    PolicyIdentity,
    PolicyVersion,
    LabelSelector,
    PolicyOperation,
    PolicyOperationType,
    SecurityInvariant,
    SecurityInvariantSet,
    VerificationStatus,
    SearchMetrics,
    VerificationResult,
)
from temporalguard.models.transition import Action, ActionType
from temporalguard.transitions import ModelM1, ModelM2, ModelM4
from temporalguard.verification.version_domains import FutureVersionDomainBuilder
from temporalguard.planning.models import DeploymentPlan, PlanBatch
from temporalguard.planning.exact_plan_validator import ExactPlanValidator
from temporalguard.planning.batch_verifier import BatchVerifier
from temporalguard.planning.boundary_graph import EdgeValidity
from temporalguard.planning.plan_cache import PlanVerificationCache


def _inv_setup():
    ns = {"default": Namespace.create("default")}
    web = Pod.create("web", "default", {"app": "web"})
    api = Pod.create("api", "default", {"app": "api"})
    pods = [web, api]
    inv = SecurityInvariant.create(
        "SEC-1", "forbidden-connectivity",
        source_pod_selector=LabelSelector.create({"app": "web"}),
        dest_pod_selector=LabelSelector.create({"app": "api"}),
        ports=(80,),
    )
    inv_set = SecurityInvariantSet.create("invs", [inv])
    return ns, pods, inv_set


def test_1_exact_plan_validator_rejects_empty_duplicate_unknown_and_bad_deps():
    ns, pods, inv_set = _inv_setup()
    p1 = PolicyIdentity("default", "p1")
    v1 = PolicyVersion.create(p1, "v1", LabelSelector.create({"app": "api"}), ["Ingress"], ingress_rules=())
    p2 = PolicyIdentity("default", "p2")
    v2 = PolicyVersion.create(p2, "v1", LabelSelector.create({"app": "api"}), ["Ingress"], ingress_rules=())

    op1 = PolicyOperation(1, PolicyOperationType.CREATE, p1, v1)
    op2 = PolicyOperation(2, PolicyOperationType.CREATE, p2, v2, depends_on=(1,))
    validator = ExactPlanValidator([v1], [op1, op2], pods, ns, inv_set)

    # 1a. Empty plan when scenario has required operations
    res_empty = validator.validate(DeploymentPlan("empty", "s", "M4-BARRIER", ()))
    assert res_empty.is_valid is False
    assert "MISSING_REQUIRED_OPERATIONS" in res_empty.reason

    # 1b. Duplicate operation ID
    res_dup = validator.validate(DeploymentPlan("dup", "s", "M4-BARRIER", (PlanBatch(0, (1, 1)), PlanBatch(1, (2,)))))
    assert res_dup.is_valid is False
    assert "DUPLICATE_OPERATION_IN_PLAN" in res_dup.reason

    # 1c. Unknown operation ID
    res_unk = validator.validate(DeploymentPlan("unk", "s", "M4-BARRIER", (PlanBatch(0, (1, 99)),)))
    assert res_unk.is_valid is False
    assert "UNKNOWN_OPERATION_IN_PLAN" in res_unk.reason

    # 1d. Dependency violation (op 2 in batch 0, op 1 in batch 1)
    res_dep = validator.validate(DeploymentPlan("dep", "s", "M4-BARRIER", (PlanBatch(0, (2,)), PlanBatch(1, (1,)))))
    assert res_dep.is_valid is False
    assert "INVALID_DEPENDENCY_ORDER" in res_dep.reason


def test_2_batch_cache_preserves_deadlock_invalid_decision():
    ns, pods, inv_set = _inv_setup()
    p1 = PolicyIdentity("default", "p1")
    v1 = PolicyVersion.create(p1, "v1", LabelSelector.create({"app": "api"}), ["Ingress"], ingress_rules=())
    op1 = PolicyOperation(1, PolicyOperationType.CREATE, p1, v1)

    cache = PlanVerificationCache()
    bv = BatchVerifier(pods, ns, inv_set, cache=cache, use_icep=False)

    # Simulate SAFE_WITHIN_MODEL with deadlocks_observed=1
    deadlock_res = VerificationResult(
        status=VerificationStatus.SAFE_WITHIN_MODEL,
        model_name="M2_ASYNCHRONOUS",
        scenario_id="batch-verification",
        algorithm="TG-EXACT",
        metrics=SearchMetrics(deadlocks_observed=1),
    )
    with patch("temporalguard.planning.batch_verifier.ExactVerifier.verify", return_value=deadlock_res):
        v1_res, r1 = bv.verify_batch([], [op1])
        assert v1_res == EdgeValidity.INVALID
        assert "DEADLOCK_DETECTED" in r1

    # Second call MUST hit cache and return INVALID (never VALID / CACHED_SAFE)
    v2_res, r2 = bv.verify_batch([], [op1])
    assert v2_res == EdgeValidity.INVALID
    assert "CACHED_INVALID" in r2


def test_3_m1_and_m2_nonconsecutive_op_id_completion_mask():
    _, pods, _ = _inv_setup()
    p1 = PolicyIdentity("default", "p1")
    v1 = PolicyVersion.create(p1, "v1", LabelSelector.create({"app": "api"}), ["Ingress"], ingress_rules=())
    op3 = PolicyOperation(3, PolicyOperationType.CREATE, p1, v1)  # non-consecutive op_id=3!

    m1 = ModelM1([], [op3], pods)
    s0_m1 = m1.get_initial_state()
    assert m1.is_goal(s0_m1) is False
    act_m1 = m1.get_enabled_actions(s0_m1)[0]
    s1_m1 = m1.generate_successors(s0_m1, act_m1)[0]
    assert m1.is_goal(s1_m1) is True

    m2 = ModelM2([], [op3], pods)
    s0_m2 = m2.get_initial_state()
    assert m2.is_goal(s0_m2) is False
    s_sub = m2.generate_successors(s0_m2, m2.get_enabled_actions(s0_m2)[0])[0]
    assert m2.is_goal(s_sub) is False
    curr = s_sub
    while m2.get_enabled_actions(curr):
        curr = m2.generate_successors(curr, m2.get_enabled_actions(curr)[0])[0]
    assert m2.is_goal(curr) is True


def test_4_m4_future_version_domain_compatibility():
    _, pods, _ = _inv_setup()
    p1 = PolicyIdentity("default", "p1")
    v1 = PolicyVersion.create(p1, "v1", LabelSelector.create({"app": "api"}), ["Ingress"], ingress_rules=())
    op1 = PolicyOperation(1, PolicyOperationType.CREATE, p1, v1)
    plan = DeploymentPlan("p", "s", "M4-BARRIER", (PlanBatch(0, (1,)),))

    m4 = ModelM4([], [op1], pods, plan)
    s0 = m4.get_initial_state()
    domains = FutureVersionDomainBuilder.build_future_domains(s0, m4, pods)
    assert "default/api" in domains
    assert v1 in domains["default/api"][p1]
    assert None in domains["default/api"][p1]


def test_5_m2_and_m4_fifo_uses_submission_order_not_op_id():
    _, pods, _ = _inv_setup()
    p1 = PolicyIdentity("default", "p1")
    v1 = PolicyVersion.create(p1, "v1", LabelSelector.create({"app": "api"}), ["Ingress"], ingress_rules=())
    v2 = PolicyVersion.create(p1, "v2", LabelSelector.create({"app": "api"}), ["Ingress"], ingress_rules=())

    # op2 (REPLACE) vs op1 (REPLACE): suppose both are enabled; submit op2 FIRST, then op1 SECOND
    op1 = PolicyOperation(1, PolicyOperationType.REPLACE, p1, v1)
    op2 = PolicyOperation(2, PolicyOperationType.REPLACE, p1, v2)

    m2 = ModelM2([v1], [op1, op2], pods)
    s0 = m2.get_initial_state()
    # Submit op_id=2 first
    s_after_2 = m2.generate_successors(s0, Action(ActionType.SUBMIT_REPLACE, op_id=2, policy_identity=p1))[0]
    # Submit op_id=1 second
    s_after_2_1 = m2.generate_successors(s_after_2, Action(ActionType.SUBMIT_REPLACE, op_id=1, policy_identity=p1))[0]

    # Enabled COMMIT_ENDPOINT actions must be for op_id=2 FIRST (because op2 was submitted first!)
    commits = [a for a in m2.get_enabled_actions(s_after_2_1) if a.action_type == ActionType.COMMIT_ENDPOINT]
    assert len(commits) > 0
    assert all(c.event is not None and c.event.op_id == 2 for c in commits)

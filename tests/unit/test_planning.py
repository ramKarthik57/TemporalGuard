import pytest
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
from temporalguard.planning.plan_schema import (
    load_deployment_plan_yaml,
    dump_deployment_plan_yaml,
)
from temporalguard.planning.exact_plan_validator import ExactPlanValidator
from temporalguard.planning.barrier_optimizer import BarrierOptimizer
from temporalguard.planning.exhaustive_planner import ExhaustivePlanner


@pytest.fixture
def sample_workloads():
    ns = Namespace("prod", {"env": "prod"})
    p_fe = Pod("fe", "prod", {"role": "frontend"})
    p_be = Pod("be", "prod", {"role": "backend"})
    p_db = Pod("db", "prod", {"role": "database"})
    return [p_fe, p_be, p_db], {"prod": ns}


@pytest.fixture
def sample_invariants():
    inv = SecurityInvariant(
        invariant_id="SEC-001",
        inv_type=InvariantType.FORBIDDEN,
        description="Frontend must never access database directly",
        source_pod_selector=LabelSelector.create(match_labels={"role": "frontend"}),
        dest_pod_selector=LabelSelector.create(match_labels={"role": "database"}),
        ports=(5432,),
    )
    return SecurityInvariantSet("test-invariants", (inv,))


def test_plan_yaml_serialization_and_tampering():
    batch1 = PlanBatch(batch_index=0, operation_ids=(1,), synchronize_after=True)
    batch2 = PlanBatch(batch_index=1, operation_ids=(2,), synchronize_after=True)
    plan = DeploymentPlan(
        name="test-plan",
        scenario_id="s31",
        operational_model="M4-BARRIER",
        batches=(batch1, batch2),
    )
    
    yaml_str = dump_deployment_plan_yaml(plan)
    assert "apiVersion: temporalguard.io/v1alpha1" in yaml_str
    assert "kind: DeploymentPlan" in yaml_str
    
    loaded = load_deployment_plan_yaml(yaml_str)
    assert loaded.name == plan.name
    assert loaded.internal_barrier_count == 1
    assert loaded.all_operation_ids == (1, 2)

    # Tampering test: tamper with a batch operation
    tampered_yaml = yaml_str.replace("operation_ids:\n    - 1", "operation_ids:\n    - 999")
    with pytest.raises(ValueError, match="Plan integrity hash mismatch"):
        load_deployment_plan_yaml(tampered_yaml)


def test_bmrup_s31_barrier_synthesis(sample_workloads, sample_invariants):
    pods, namespaces = sample_workloads
    invs = sample_invariants

    pol_id_a = PolicyIdentity("prod", "pol-a")
    pol_id_b = PolicyIdentity("prod", "pol-b")

    # pol-a initially allows backend -> database on 5432
    rule_be = NetworkPolicyIngressRule(
        from_peers=(NetworkPolicyPeer(pod_selector=LabelSelector.create(match_labels={"role": "backend"})),),
        ports=(NetworkPolicyPort(protocol="TCP", port=5432),),
    )
    pol_a_v1 = PolicyVersion(pol_id_a, 1, "v1", LabelSelector.create(match_labels={"role": "database"}), ("Ingress",), ingress_rules=(rule_be,))
    pol_b_v1 = PolicyVersion(pol_id_b, 1, "v1", LabelSelector.create(match_labels={"role": "database"}), ("Ingress",), ingress_rules=(rule_be,))

    op1 = PolicyOperation(op_id=1, op_type=PolicyOperationType.CREATE, identity=pol_id_b, target_version=pol_b_v1)
    op2 = PolicyOperation(op_id=2, op_type=PolicyOperationType.DELETE, identity=pol_id_a, depends_on=(1,))

    # 1. Run BMRUP planner
    optimizer = BarrierOptimizer(
        initial_policies=[pol_a_v1],
        operations=[op1, op2],
        pods=pods,
        namespaces=namespaces,
        invariants=invs,
        scenario_id="s31-test",
    )
    result = optimizer.plan()

    assert result.status == PlanningStatus.ROBUST_SAFE_PLAN_FOUND
    assert result.plan is not None
    assert result.internal_barrier_count == 1
    assert result.validation_result is not None
    assert result.validation_result.is_valid is True
    assert result.validation_result.safety_verified is True
    assert result.validation_result.deadlock_freedom_verified is True
    assert result.validation_result.universal_completion_verified is True


def test_bmrup_vs_exhaustive_differential(sample_workloads, sample_invariants):
    pods, namespaces = sample_workloads
    invs = sample_invariants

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

    # Oracle Exhaustive Planner
    oracle = ExhaustivePlanner(
        initial_policies=[pol_a_v1],
        operations=[op1, op2],
        pods=pods,
        namespaces=namespaces,
        invariants=invs,
        scenario_id="s31-oracle",
    )
    oracle_res = oracle.plan()

    # BMRUP Optimizer
    bmrup = BarrierOptimizer(
        initial_policies=[pol_a_v1],
        operations=[op1, op2],
        pods=pods,
        namespaces=namespaces,
        invariants=invs,
        scenario_id="s31-bmrup",
    )
    bmrup_res = bmrup.plan()

    assert oracle_res.status == bmrup_res.status
    assert oracle_res.internal_barrier_count == bmrup_res.internal_barrier_count
    assert oracle_res.optimality_status == OptimalityStatus.OPTIMAL_WITHIN_DECLARED_PLAN_SPACE
    assert bmrup_res.optimality_status == OptimalityStatus.OPTIMAL_WITHIN_DECLARED_PLAN_SPACE


def test_validator_detects_unsafe_zero_barrier_plan(sample_workloads, sample_invariants):
    pods, namespaces = sample_workloads
    invs = sample_invariants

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

    # Create an UNSAFE zero-barrier plan combining op1 and op2 in a single batch
    unsafe_batch = PlanBatch(batch_index=0, operation_ids=(1, 2), synchronize_after=True)
    unsafe_plan = DeploymentPlan(
        name="unsafe-zero-barrier",
        scenario_id="s31",
        operational_model="M4-BARRIER",
        batches=(unsafe_batch,),
    )

    validator = ExactPlanValidator(
        initial_policies=[pol_a_v1],
        operations=[op1, op2],
        pods=pods,
        namespaces=namespaces,
        invariants=invs,
    )
    val_res = validator.validate(unsafe_plan)

    assert val_res.is_valid is False
    assert val_res.safety_verified is False
    assert val_res.counterexample is not None
    assert "INVARIANT_VIOLATION" in val_res.reason

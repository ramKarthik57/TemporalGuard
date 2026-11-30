import os
import json
import pytest
from temporalguard.parser import load_scenario
from temporalguard.planning.models import PlanningStatus, OptimalityStatus
from temporalguard.planning.barrier_optimizer import BarrierOptimizer
from temporalguard.planning.exhaustive_planner import ExhaustivePlanner


@pytest.mark.parametrize("scenario_num", [51, 52, 53, 54, 55])
def test_differential_bmrup_vs_exhaustive_on_s51_s55(scenario_num):
    s_id = f"s{scenario_num}"
    sc_path = os.path.join("scenarios", s_id)
    if not os.path.exists(sc_path):
        pytest.skip(f"Scenario {s_id} not found")

    initial_policies, operations, pods, namespaces, invariants = load_scenario(sc_path)

    # Exhaustive Oracle
    oracle = ExhaustivePlanner(
        initial_policies=initial_policies,
        operations=operations,
        pods=pods,
        namespaces=namespaces,
        invariants=invariants,
        scenario_id=s_id,
    )
    oracle_res = oracle.plan()

    # BMRUP Optimizer
    bmrup = BarrierOptimizer(
        initial_policies=initial_policies,
        operations=operations,
        pods=pods,
        namespaces=namespaces,
        invariants=invariants,
        scenario_id=s_id,
        use_icep=True,
    )
    bmrup_res = bmrup.plan()

    # Differential assertion
    assert oracle_res.status == bmrup_res.status
    if oracle_res.status == PlanningStatus.ROBUST_SAFE_PLAN_FOUND:
        assert oracle_res.internal_barrier_count == bmrup_res.internal_barrier_count
        assert bmrup_res.validation_result is not None
        assert bmrup_res.validation_result.is_valid is True

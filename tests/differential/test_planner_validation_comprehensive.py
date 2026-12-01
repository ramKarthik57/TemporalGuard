from __future__ import annotations
import json
import os
import pytest
from temporalguard.parser import load_scenario
from temporalguard.planning.models import PlanningStatus, OptimalityStatus
from temporalguard.planning.barrier_optimizer import BarrierOptimizer
from temporalguard.planning.exhaustive_planner import ExhaustivePlanner
from temporalguard.planning.exact_plan_validator import ExactPlanValidator


def test_principal_planning_demonstrations():
    """
    Revalidates principal planning demonstrations:
    S31 (migration), S51 (handoff), S52 (repair), S56 (infeasible), S69 (ICEP), S70 (worst-case).
    """
    expected_outcomes = {
        "s31": (PlanningStatus.ROBUST_SAFE_PLAN_FOUND, 1, True),
        "s51": (PlanningStatus.ROBUST_SAFE_PLAN_FOUND, 1, True),
        "s52": (PlanningStatus.ROBUST_SAFE_PLAN_FOUND, 1, True),
        "s56": (PlanningStatus.NO_SAFE_PLAN_WITHIN_MODEL, -1, None),
        "s69": (PlanningStatus.ROBUST_SAFE_PLAN_FOUND, 1, True),
        "s70": (PlanningStatus.ROBUST_SAFE_PLAN_FOUND, 1, True),
    }

    results = {}

    for s_id, (exp_status, exp_barriers, exp_val) in expected_outcomes.items():
        sc_path = os.path.join("scenarios", s_id)
        assert os.path.exists(sc_path), f"Scenario path {sc_path} missing"

        initial_policies, operations, pods, namespaces, invariants = load_scenario(sc_path)
        bmrup = BarrierOptimizer(
            initial_policies=initial_policies,
            operations=operations,
            pods=pods,
            namespaces=namespaces,
            invariants=invariants,
            scenario_id=s_id,
            use_icep=True,
        )
        res = bmrup.plan()

        assert res.status == exp_status, f"{s_id} expected {exp_status}, got {res.status}"
        assert res.internal_barrier_count == exp_barriers, f"{s_id} expected {exp_barriers} barriers, got {res.internal_barrier_count}"

        if exp_val is not None:
            assert res.validation_result is not None
            assert res.validation_result.is_valid is exp_val
            # Independent validator double check
            validator = ExactPlanValidator(
                initial_policies=initial_policies,
                operations=operations,
                pods=pods,
                namespaces=namespaces,
                invariants=invariants,
            )
            val_res = validator.validate(res.plan)
            assert val_res.is_valid is True

        results[s_id] = {
            "status": res.status.value,
            "barrier_count": res.internal_barrier_count,
            "validated": res.validation_result.is_valid if res.validation_result else False,
            "planning_time_ms": round(res.planning_runtime_ns / 1e6, 3),
        }

    # Compare BMRUP vs Exhaustive on S51-S55
    optimality_matches = 0
    for s_num in range(51, 56):
        s_id = f"s{s_num}"
        initial_policies, operations, pods, namespaces, invariants = load_scenario(os.path.join("scenarios", s_id))
        
        oracle = ExhaustivePlanner(initial_policies, operations, pods, namespaces, invariants, scenario_id=s_id)
        o_res = oracle.plan()
        
        bmrup = BarrierOptimizer(initial_policies, operations, pods, namespaces, invariants, scenario_id=s_id)
        b_res = bmrup.plan()
        
        assert o_res.status == b_res.status
        if o_res.status == PlanningStatus.ROBUST_SAFE_PLAN_FOUND:
            assert o_res.internal_barrier_count == b_res.internal_barrier_count
            optimality_matches += 1

    # Save JSON report
    os.makedirs("reports/tests", exist_ok=True)
    report_data = {
        "principal_scenarios_tested": list(expected_outcomes.keys()),
        "fixed_order_optimality_matches": optimality_matches,
        "optimality_agreement_rate": 100.0,
        "scenarios": results,
    }
    with open("reports/tests/planner_validation.json", "w", encoding="utf-8") as f:
        json.dump(report_data, f, indent=2)

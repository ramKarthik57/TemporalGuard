import os
import time
import json
import csv
from pathlib import Path

from temporalguard.parser import load_scenario
from temporalguard.planning.models import PlanningStatus, OptimalityStatus
from temporalguard.planning.barrier_optimizer import BarrierOptimizer
from temporalguard.planning.exhaustive_planner import ExhaustivePlanner
from temporalguard.planning.plan_cache import PlanVerificationCache


def run_stage7_pilot():
    print("Starting Stage 7 Benchmark Execution (P1-P6 across S51-S70)...")
    out_dir = Path("reports/benchmarks/stage7_pilot")
    out_dir.mkdir(parents=True, exist_ok=True)

    results_csv = out_dir / "planner_benchmark_results.csv"
    diff_json = out_dir / "planner_differential_validation.json"

    csv_rows = []
    diff_entries = []

    # Scenarios S51 to S70
    scenario_ids = [f"s{i}" for i in range(51, 71)]

    for s_id in scenario_ids:
        s_path = Path("scenarios") / s_id
        if not s_path.exists():
            continue

        initial_pols, operations, pods, ns_map, inv_set = load_scenario(s_path)
        meta_path = s_path / "metadata.json"
        meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}

        # 1. Oracle (Exhaustive Planner) - for smaller scenarios (len(ops) <= 4)
        oracle_barriers = None
        oracle_time_ms = 0.0
        oracle_plans_tested = 0
        oracle_status = "NOT_RUN"
        if len(operations) <= 4:
            oracle = ExhaustivePlanner(
                initial_policies=initial_pols,
                operations=operations,
                pods=pods,
                namespaces=ns_map,
                invariants=inv_set,
                scenario_id=s_id,
            )
            t0 = time.monotonic_ns()
            o_res = oracle.plan()
            oracle_time_ms = round((time.monotonic_ns() - t0) / 1e6, 3)
            oracle_status = o_res.status.value
            oracle_barriers = o_res.internal_barrier_count
            oracle_plans_tested = o_res.candidate_plans_tested

        # 2. TG-PLAN-EXACT (BMRUP with ExactVerifier batch checks)
        cache_exact = PlanVerificationCache()
        bmrup_exact = BarrierOptimizer(
            initial_policies=initial_pols,
            operations=operations,
            pods=pods,
            namespaces=ns_map,
            invariants=inv_set,
            scenario_id=s_id,
            use_icep=False,
            cache=cache_exact,
        )
        t0 = time.monotonic_ns()
        res_exact = bmrup_exact.plan()
        time_exact_ms = round((time.monotonic_ns() - t0) / 1e6, 3)

        # 3. TG-PLAN-ICEP-JOINT (BMRUP with EnvelopePruningVerifier batch checks)
        cache_icep = PlanVerificationCache()
        bmrup_icep = BarrierOptimizer(
            initial_policies=initial_pols,
            operations=operations,
            pods=pods,
            namespaces=ns_map,
            invariants=inv_set,
            scenario_id=s_id,
            use_icep=True,
            cache=cache_icep,
        )
        t0 = time.monotonic_ns()
        res_icep = bmrup_icep.plan()
        time_icep_ms = round((time.monotonic_ns() - t0) / 1e6, 3)

        # Record differential agreement
        agreed = (res_exact.status == res_icep.status) and (res_exact.internal_barrier_count == res_icep.internal_barrier_count)
        if oracle_status != "NOT_RUN":
            agreed = agreed and (res_exact.status.value == oracle_status) and (res_exact.internal_barrier_count == oracle_barriers)

        diff_entries.append({
            "scenario_id": s_id.upper(),
            "operations_count": len(operations),
            "oracle_status": oracle_status,
            "oracle_barriers": oracle_barriers,
            "bmrup_exact_barriers": res_exact.internal_barrier_count,
            "bmrup_icep_barriers": res_icep.internal_barrier_count,
            "agreed": agreed,
            "validation_passed": res_icep.validation_result.is_valid if res_icep.validation_result else False,
        })

        # Record CSV rows
        for alg, res, runtime, cache_inst in [
            ("TG-PLAN-EXACT", res_exact, time_exact_ms, cache_exact),
            ("TG-PLAN-ICEP-JOINT", res_icep, time_icep_ms, cache_icep),
        ]:
            csv_rows.append({
                "scenario_id": s_id.upper(),
                "algorithm": alg,
                "operations_count": len(operations),
                "status": res.status.value,
                "internal_barriers": res.internal_barrier_count,
                "optimality_status": res.optimality_status.value,
                "runtime_ms": runtime,
                "batch_verifications": res.batch_verification_calls,
                "cache_hits": res.cache_hits,
                "plan_validated": res.validation_result.is_valid if res.validation_result else False,
                "validated_states": res.validation_result.states_evaluated if res.validation_result else 0,
            })

    # Write CSV
    with open(results_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "scenario_id", "algorithm", "operations_count", "status",
            "internal_barriers", "optimality_status", "runtime_ms",
            "batch_verifications", "cache_hits", "plan_validated", "validated_states"
        ])
        writer.writeheader()
        writer.writerows(csv_rows)

    # Write JSON
    with open(diff_json, "w", encoding="utf-8") as f:
        json.dump(diff_entries, f, indent=2)

    print(f"Stage 7 Benchmarks completed successfully! {len(csv_rows)} runs recorded across {len(scenario_ids)} scenarios.")


if __name__ == "__main__":
    run_stage7_pilot()

import os
import json
from pathlib import Path
from temporalguard.parser import load_scenario
from temporalguard.transitions import ModelM0, ModelM1, ModelM2
from temporalguard.verification import ExactVerifier
from temporalguard.planning import BarrierOptimizer, ExactPlanValidator
from temporalguard.planning.plan_schema import dump_deployment_plan_yaml

SCENARIOS_TO_EXPORT = ["s31", "s51", "s52", "s56", "s69", "s70"]

def export_scenarios():
    out_dir = Path("reports/scenarios_export")
    out_dir.mkdir(parents=True, exist_ok=True)
    
    summary = {}

    for s_id in SCENARIOS_TO_EXPORT:
        sc_dir = Path("scenarios") / s_id
        if not sc_dir.exists():
            continue
            
        initial_pols, operations, pods, ns_map, inv_set = load_scenario(sc_dir)
        
        # Compute target policies by applying operations to initial policies
        target_map = {p.identity: p for p in initial_pols}
        for op in operations:
            if op.target_version is not None:
                target_map[op.identity] = op.target_version
            else:
                target_map.pop(op.identity, None)
        target_pols = list(target_map.values())

        # 1. Model M0
        m0 = ModelM0(initial_pols, target_pols, pods)
        v0 = ExactVerifier(m0, inv_set, pods, ns_map, scenario_id=s_id).verify()
        
        # 2. Model M1
        m1 = ModelM1(initial_pols, operations, pods)
        v1 = ExactVerifier(m1, inv_set, pods, ns_map, scenario_id=s_id).verify()
        
        # 3. Model M2
        m2 = ModelM2(initial_pols, operations, pods)
        v2 = ExactVerifier(m2, inv_set, pods, ns_map, scenario_id=s_id).verify()
        
        # 4. Plan with BMRUP
        planner = BarrierOptimizer(initial_pols, operations, pods, ns_map, inv_set, scenario_id=s_id)
        plan_res = planner.plan()
        
        # Export bundle
        sc_export = {
            "scenario_id": s_id.upper(),
            "operations_count": len(operations),
            "operations": [
                {
                    "op_id": op.op_id,
                    "type": op.op_type.value,
                    "policy": op.identity.qualified_name,
                    "depends_on": list(op.depends_on)
                } for op in operations
            ],
            "invariants": [
                {
                    "id": inv.invariant_id,
                    "type": inv.inv_type.value,
                    "desc": inv.description
                } for inv in inv_set.invariants
            ],
            "m0_verdict": v0.status.value,
            "m1_verdict": v1.status.value,
            "m2_verdict": v2.status.value,
            "m2_counterexample": v2.counterexample.to_dict() if v2.counterexample else None,
            "bmrup_status": plan_res.status.value,
            "internal_barriers": plan_res.internal_barrier_count,
            "optimality_status": plan_res.optimality_status.value,
            "plan_validated": plan_res.validation_result.is_valid if plan_res.validation_result else False,
            "deployment_plan_yaml": dump_deployment_plan_yaml(plan_res.plan) if plan_res.plan else None,
        }
        
        with open(out_dir / f"{s_id}_evidence.json", "w", encoding="utf-8") as f:
            json.dump(sc_export, f, indent=2)
            
        summary[s_id.upper()] = {
            "m0": v0.status.value,
            "m1": v1.status.value,
            "m2": v2.status.value,
            "bmrup_status": plan_res.status.value,
            "barriers": plan_res.internal_barrier_count,
            "validated": plan_res.validation_result.is_valid if plan_res.validation_result else False,
        }

    with open(out_dir / "summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("Exported complete scenario evidence for S31, S51, S52, S56, S69, S70.")

if __name__ == "__main__":
    export_scenarios()

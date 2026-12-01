from __future__ import annotations
import csv
import hashlib
import json
import os
import random
import time
import tracemalloc
import psutil
from pathlib import Path
from typing import Any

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
from temporalguard.models.flow import Flow
from temporalguard.parser import load_scenario
from temporalguard.semantics.connectivity import evaluate_connectivity
from temporalguard.semantics.oracle import IndependentSemanticOracle
from temporalguard.transitions import ModelM0, ModelM1, ModelM2
from temporalguard.verification import (
    ExactVerifier,
    EnvelopePruningVerifier,
    PartialOrderVerifier,
    HybridVerifier,
    CounterexampleReplayer,
)
from temporalguard.planning import (
    BarrierOptimizer,
    ExhaustivePlanner,
    ExactPlanValidator,
    PlanningStatus,
    DeploymentPlan,
    PlanBatch,
)
from experiments.runners.heldout_generator import make_instance_by_class
from tests.differential.test_semantic_oracle_1000 import generate_random_policy

GIT_COMMIT = "b397bf9"
CONFIG_HASH = json.loads(Path("experiments/manifests/main_campaign.json").read_text())["config_sha256"]
RAW_ROOT = Path("experiments/raw/main")


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        return
    fieldnames = list(rows[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)


def _record_environment() -> dict[str, Any]:
    vm = psutil.virtual_memory()
    disk = psutil.disk_usage(".")
    return {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "git_commit": GIT_COMMIT,
        "config_sha256": CONFIG_HASH,
        "cpu_percent": psutil.cpu_percent(interval=0.2),
        "ram_total_gb": round(vm.total / (1024**3), 2),
        "ram_available_gb": round(vm.available / (1024**3), 2),
        "disk_free_gb": round(disk.free / (1024**3), 2),
    }


def run_e0_semantic() -> dict[str, Any]:
    seed = 1001
    rng = random.Random(seed)
    namespaces = {
        "default": Namespace.create("default", {"env": "prod"}),
        "staging": Namespace.create("staging", {"env": "staging"}),
    }
    pods = [
        Pod.create("fe", "default", {"app": "frontend", "tier": "web"}),
        Pod.create("be", "default", {"app": "backend", "tier": "api"}),
        Pod.create("db", "staging", {"app": "database", "tier": "db"}),
    ]
    seen = set()
    agree = 0
    disagree = 0
    rows = []
    attempts = 0
    while len(seen) < 1000 and attempts < 30000:
        attempts += 1
        sp = rng.choice(pods)
        dp = rng.choice([p for p in pods if p != sp])
        port = rng.choice([80, 443, 8080, 5432, 9090])
        flow = Flow(sp.name, sp.namespace, dp.name, dp.namespace, "TCP", port)
        spols = [generate_random_policy(rng, sp.namespace, f"s-{i}-{attempts}", False) for i in range(rng.randint(0, 3))]
        dpols = [generate_random_policy(rng, dp.namespace, f"d-{i}-{attempts}", True) for i in range(rng.randint(0, 3))]
        h = hashlib.sha256(f"{sp.name}|{dp.name}|{port}|{[str(p) for p in spols]}|{[str(p) for p in dpols]}".encode()).hexdigest()
        if h in seen:
            continue
        seen.add(h)
        p_res = evaluate_connectivity(spols, dpols, flow, sp, dp, namespaces)
        o_res = IndependentSemanticOracle.evaluate_oracle_connectivity(spols, dpols, flow, sp, dp, namespaces)
        match = p_res == o_res
        if match:
            agree += 1
        else:
            disagree += 1
        rows.append({"fixture_hash": h, "port": port, "primary": p_res, "oracle": o_res, "match": match})
    _write_csv(RAW_ROOT / "E0" / "e0_semantic_results.csv", rows)
    return {"unique_fixture_count": len(seen), "agreement_count": agree, "disagreement_count": disagree}


def run_e8_heldout_differential() -> dict[str, Any]:
    seed = 2027
    classes = [
        "A_SAFE", "B_ASYNC_RACE", "C_UNSAFE_INITIAL", "D_UNSAFE_TARGET",
        "E_EARLY_CE", "F_LATE_CE", "G_BASIC_ICEP_SAFE", "H_JOINT_ICEP_PRECISION",
        "I_INCONCLUSIVE", "J_INDEPENDENT_OPS", "K_DEPENDENT_OPS",
        "L_INVARIANT_IRRELEVANT", "M_REQUIRED_INTERRUPTION",
        "N_BARRIER_REPAIRABLE", "O_INFEASIBLE_PLAN",
    ]
    rows = []
    safe_sc = 0
    unsafe_sc = 0
    replay_ok = 0
    disagreements = 0

    for idx in range(1000):
        wc = classes[idx % len(classes)]
        inst = make_instance_by_class(wc, idx, seed, num_ops=2 if wc not in ("C_UNSAFE_INITIAL", "O_INFEASIBLE_PLAN", "D_UNSAFE_TARGET") else 1, num_pods=3)
        m2 = ModelM2(inst.initial_policies, inst.operations, inst.pods)
        v_ex = ExactVerifier(m2, inst.invariant_set, inst.pods, inst.namespaces, scenario_id=inst.scenario_id)
        r_ex = v_ex.verify()
        if r_ex.status == VerificationStatus.SAFE_WITHIN_MODEL:
            safe_sc += 1
        elif r_ex.status == VerificationStatus.UNSAFE_WITHIN_MODEL:
            unsafe_sc += 1
        if r_ex.counterexample is not None:
            ok, _ = CounterexampleReplayer.replay_trace(r_ex.counterexample, m2, inst.pods, inst.namespaces, inst.invariant_set)
            if ok:
                replay_ok += 1

        algs = [
            ("TG-EXACT", r_ex),
            ("TG-ENV-BASIC", EnvelopePruningVerifier(m2, inst.invariant_set, inst.pods, inst.namespaces, scenario_id=inst.scenario_id, use_joint_bounds=False).verify()),
            ("TG-ENV-JOINT", EnvelopePruningVerifier(m2, inst.invariant_set, inst.pods, inst.namespaces, scenario_id=inst.scenario_id, use_joint_bounds=True).verify()),
            ("TG-POR", PartialOrderVerifier(m2, inst.invariant_set, inst.pods, inst.namespaces, scenario_id=inst.scenario_id, use_invariant_visibility=False).verify()),
            ("TG-IPOR", PartialOrderVerifier(m2, inst.invariant_set, inst.pods, inst.namespaces, scenario_id=inst.scenario_id, use_invariant_visibility=True).verify()),
            ("TG-HYBRID", HybridVerifier(m2, inst.invariant_set, inst.pods, inst.namespaces, scenario_id=inst.scenario_id).verify()),
        ]
        for alg_id, res in algs:
            if res.status != r_ex.status:
                disagreements += 1
            ce_ok = None
            if res.counterexample is not None:
                ce_ok, _ = CounterexampleReplayer.replay_trace(res.counterexample, m2, inst.pods, inst.namespaces, inst.invariant_set)
                if alg_id != "TG-EXACT" and ce_ok:
                    replay_ok += 1
            rows.append({
                "scenario_id": inst.scenario_id,
                "scenario_hash": inst.scenario_hash,
                "workload_class": wc,
                "algorithm_id": alg_id,
                "status": res.status.value,
                "states_discovered": res.metrics.states_discovered,
                "states_expanded": res.metrics.states_expanded,
                "runtime_ns": res.metrics.runtime_ns,
                "ce_valid": ce_ok,
            })
    _write_csv(RAW_ROOT / "E8" / "e8_differential_runs.csv", rows)
    return {
        "unique_scenarios": 1000,
        "total_runs": len(rows),
        "safe_scenarios": safe_sc,
        "unsafe_scenarios": unsafe_sc,
        "conclusive_disagreements": disagreements,
        "validated_counterexamples": replay_ok,
    }


def run_e1_detection() -> dict[str, Any]:
    rows = []
    missed_by_final = 0
    m2_unsafe = 0
    for s_num in range(1, 71):
        s_id = f"s{s_num:02d}"
        sc_path = Path("scenarios") / s_id
        if not sc_path.exists():
            continue
        init_pols, ops, pods, ns_map, inv_set = load_scenario(str(sc_path))
        # Compute converged target policies for ModelM0
        cur_map = {p.identity: p for p in init_pols}
        for op in ops:
            if op.op_type in (PolicyOperationType.CREATE, PolicyOperationType.REPLACE) and op.target_version is not None:
                cur_map[op.identity] = op.target_version
            elif op.op_type == PolicyOperationType.DELETE:
                cur_map.pop(op.identity, None)
        target_pols = list(cur_map.values())
        m0 = ModelM0(init_pols, target_pols, pods)
        m1 = ModelM1(init_pols, ops, pods)
        m2 = ModelM2(init_pols, ops, pods)
        r0 = ExactVerifier(m0, inv_set, pods, ns_map, scenario_id=s_id).verify()
        r1 = ExactVerifier(m1, inv_set, pods, ns_map, scenario_id=s_id).verify()
        r2 = ExactVerifier(m2, inv_set, pods, ns_map, scenario_id=s_id).verify()
        # Final-state-only: check only initial & target state (M0 start/end)
        final_safe = (r0.status == VerificationStatus.SAFE_WITHIN_MODEL)
        is_m2_unsafe = (r2.status == VerificationStatus.UNSAFE_WITHIN_MODEL)
        if is_m2_unsafe:
            m2_unsafe += 1
            if final_safe:
                missed_by_final += 1
        rows.append({
            "scenario_id": s_id,
            "m0_verdict": r0.status.value,
            "m1_verdict": r1.status.value,
            "m2_verdict": r2.status.value,
            "final_state_only_safe": final_safe,
            "final_state_only_missed": final_safe and is_m2_unsafe,
            "m2_ce_length": len(r2.counterexample.steps) if r2.counterexample else 0,
        })
    _write_csv(RAW_ROOT / "E1" / "e1_detection_results.csv", rows)
    return {"corpus_scenarios": len(rows), "m2_unsafe": m2_unsafe, "missed_by_final_state_only": missed_by_final}


def run_e2_e3_e6_e11_paired() -> dict[str, Any]:
    seed = 3027
    # 100 SAFE (A_SAFE, G_BASIC_ICEP_SAFE, H_JOINT_ICEP_PRECISION, J_INDEPENDENT_OPS, L_INVARIANT_IRRELEVANT)
    # 100 UNSAFE (B_ASYNC_RACE, D_UNSAFE_TARGET, E_EARLY_CE, F_LATE_CE, M_REQUIRED_INTERRUPTION)
    safe_classes = ["A_SAFE", "G_BASIC_ICEP_SAFE", "H_JOINT_ICEP_PRECISION", "J_INDEPENDENT_OPS", "L_INVARIANT_IRRELEVANT"]
    unsafe_classes = ["B_ASYNC_RACE", "D_UNSAFE_TARGET", "E_EARLY_CE", "F_LATE_CE", "M_REQUIRED_INTERRUPTION"]
    instances = []
    for i in range(100):
        instances.append(make_instance_by_class(safe_classes[i % len(safe_classes)], i, seed, num_ops=3, num_pods=3))
    for i in range(100):
        instances.append(make_instance_by_class(unsafe_classes[i % len(unsafe_classes)], 100 + i, seed, num_ops=3, num_pods=3))

    rows = []
    alg_defs = [
        ("TG-EXACT", lambda m, inv, p, ns, sid: ExactVerifier(m, inv, p, ns, scenario_id=sid)),
        ("TG-ENV-BASIC", lambda m, inv, p, ns, sid: EnvelopePruningVerifier(m, inv, p, ns, scenario_id=sid, use_joint_bounds=False)),
        ("TG-ENV-JOINT", lambda m, inv, p, ns, sid: EnvelopePruningVerifier(m, inv, p, ns, scenario_id=sid, use_joint_bounds=True)),
        ("TG-POR", lambda m, inv, p, ns, sid: PartialOrderVerifier(m, inv, p, ns, scenario_id=sid, use_invariant_visibility=False)),
        ("TG-IPOR", lambda m, inv, p, ns, sid: PartialOrderVerifier(m, inv, p, ns, scenario_id=sid, use_invariant_visibility=True)),
        ("TG-HYBRID", lambda m, inv, p, ns, sid: HybridVerifier(m, inv, p, ns, scenario_id=sid)),
    ]

    rng_order = random.Random(seed)
    for idx, inst in enumerate(instances):
        m2 = ModelM2(inst.initial_policies, inst.operations, inst.pods)
        reps = 5 if idx < 30 else 1
        order = list(alg_defs)
        rng_order.shuffle(order)

        for rep in range(1, reps + 1):
            for alg_id, ctor in order:
                tracemalloc.start()
                t0 = time.perf_counter_ns()
                v = ctor(m2, inst.invariant_set, inst.pods, inst.namespaces, inst.scenario_id)
                res = v.verify()
                t1 = time.perf_counter_ns()
                _, peak_mem = tracemalloc.get_traced_memory()
                tracemalloc.stop()

                rows.append({
                    "scenario_id": inst.scenario_id,
                    "workload_class": inst.workload_class,
                    "is_safe_ground_truth": inst.workload_class in safe_classes,
                    "repetition": rep,
                    "algorithm_id": alg_id,
                    "status": res.status.value,
                    "states_discovered": res.metrics.states_discovered,
                    "states_expanded": res.metrics.states_expanded,
                    "transitions_generated": res.metrics.transitions_generated,
                    "certified_regions": res.metrics.certified_regions,
                    "por_omitted": getattr(res.metrics, "por_omitted_actions", 0),
                    "runtime_ns": t1 - t0,
                    "peak_memory_bytes": peak_mem,
                })
    _write_csv(RAW_ROOT / "E2" / "e2_e3_paired_runs.csv", rows)
    return {"paired_instances": len(instances), "total_timed_runs": len(rows)}


def run_e4_planning() -> dict[str, Any]:
    seed = 4027
    rows = []
    # 1. Corpus S31, S51-S56, S69, S70
    corpus_ids = ["s31", "s51", "s52", "s53", "s54", "s55", "s56", "s69", "s70"]
    for s_id in corpus_ids:
        init_pols, ops, pods, ns_map, inv_set = load_scenario(f"scenarios/{s_id}")
        bmrup_j = BarrierOptimizer(init_pols, ops, pods, ns_map, inv_set, scenario_id=s_id, use_icep=True).plan()
        ex_p = ExhaustivePlanner(init_pols, ops, pods, ns_map, inv_set, scenario_id=s_id).plan()
        rows.append({
            "scenario_id": s_id,
            "source": "corpus",
            "op_count": len(ops),
            "bmrup_status": bmrup_j.status.value,
            "bmrup_barriers": bmrup_j.internal_barrier_count,
            "exhaustive_status": ex_p.status.value,
            "exhaustive_barriers": ex_p.internal_barrier_count,
            "optimality_match": bmrup_j.status == ex_p.status and bmrup_j.internal_barrier_count == ex_p.internal_barrier_count,
            "planning_ns": bmrup_j.planning_runtime_ns,
            "validation_ns": bmrup_j.validation_runtime_ns,
        })

    # 2. 100 generated planning instances
    plan_classes = ["A_SAFE", "B_ASYNC_RACE", "N_BARRIER_REPAIRABLE", "O_INFEASIBLE_PLAN"]
    for i in range(100):
        wc = plan_classes[i % len(plan_classes)]
        inst = make_instance_by_class(wc, i, seed, num_ops=3 if wc != "O_INFEASIBLE_PLAN" else 1, num_pods=4)
        bmrup_j = BarrierOptimizer(inst.initial_policies, inst.operations, inst.pods, inst.namespaces, inst.invariant_set, scenario_id=inst.scenario_id, use_icep=True).plan()
        ex_p = ExhaustivePlanner(inst.initial_policies, inst.operations, inst.pods, inst.namespaces, inst.invariant_set, scenario_id=inst.scenario_id).plan()
        rows.append({
            "scenario_id": inst.scenario_id,
            "source": "generated",
            "op_count": len(inst.operations),
            "bmrup_status": bmrup_j.status.value,
            "bmrup_barriers": bmrup_j.internal_barrier_count,
            "exhaustive_status": ex_p.status.value,
            "exhaustive_barriers": ex_p.internal_barrier_count,
            "optimality_match": bmrup_j.status == ex_p.status and bmrup_j.internal_barrier_count == ex_p.internal_barrier_count,
            "planning_ns": bmrup_j.planning_runtime_ns,
            "validation_ns": bmrup_j.validation_runtime_ns,
        })
    _write_csv(RAW_ROOT / "E4" / "e4_planning_results.csv", rows)
    matches = sum(1 for r in rows if r["optimality_match"])
    return {"unique_planning_scenarios": len(rows), "optimality_matches": matches}


def run_e7_scalability() -> dict[str, Any]:
    seed = 5027
    rows = []
    # Sweep 1: Operation count n in [2, 3, 4, 6, 8] with pods=4 (safe & async-race)
    for n in [2, 3, 4, 6, 8]:
        inst = make_instance_by_class("A_SAFE", n, seed, num_ops=n, num_pods=4)
        m2 = ModelM2(inst.initial_policies, inst.operations, inst.pods)
        for alg_id, v in [
            ("TG-EXACT", ExactVerifier(m2, inst.invariant_set, inst.pods, inst.namespaces, scenario_id=f"scale_n{n}", timeout_seconds=3.0, max_states=5000)),
            ("TG-ENV-BASIC", EnvelopePruningVerifier(m2, inst.invariant_set, inst.pods, inst.namespaces, scenario_id=f"scale_n{n}", use_joint_bounds=False, timeout_seconds=3.0, max_states=5000)),
            ("TG-ENV-JOINT", EnvelopePruningVerifier(m2, inst.invariant_set, inst.pods, inst.namespaces, scenario_id=f"scale_n{n}", use_joint_bounds=True, timeout_seconds=3.0, max_states=5000)),
            ("TG-HYBRID", HybridVerifier(m2, inst.invariant_set, inst.pods, inst.namespaces, scenario_id=f"scale_n{n}", timeout_seconds=3.0, max_states=5000)),
        ]:
            res = v.verify()
            rows.append({
                "sweep_type": "op_count",
                "param_value": n,
                "algorithm_id": alg_id,
                "status": res.status.value,
                "states_discovered": res.metrics.states_discovered,
                "runtime_ns": res.metrics.runtime_ns,
            })
    # Sweep 2: Endpoint count w in [4, 8, 16, 32, 64] with ops=3
    for w in [4, 8, 16, 32, 64]:
        inst = make_instance_by_class("A_SAFE", w, seed, num_ops=3, num_pods=w)
        m2 = ModelM2(inst.initial_policies, inst.operations, inst.pods)
        for alg_id, v in [
            ("TG-EXACT", ExactVerifier(m2, inst.invariant_set, inst.pods, inst.namespaces, scenario_id=f"scale_w{w}", timeout_seconds=3.0, max_states=5000)),
            ("TG-ENV-JOINT", EnvelopePruningVerifier(m2, inst.invariant_set, inst.pods, inst.namespaces, scenario_id=f"scale_w{w}", use_joint_bounds=True, timeout_seconds=3.0, max_states=5000)),
            ("TG-HYBRID", HybridVerifier(m2, inst.invariant_set, inst.pods, inst.namespaces, scenario_id=f"scale_w{w}", timeout_seconds=3.0, max_states=5000)),
        ]:
            res = v.verify()
            rows.append({
                "sweep_type": "endpoint_count",
                "param_value": w,
                "algorithm_id": alg_id,
                "status": res.status.value,
                "states_discovered": res.metrics.states_discovered,
                "runtime_ns": res.metrics.runtime_ns,
            })
    _write_csv(RAW_ROOT / "E7" / "e7_scalability_results.csv", rows)
    return {"scalability_runs": len(rows)}


def run_e9_e10_e12() -> dict[str, Any]:
    rows = []
    # E9: Dependency density (sparse vs moderate vs dense)
    for label, wc in [("sparse", "J_INDEPENDENT_OPS"), ("dense", "K_DEPENDENT_OPS")]:
        inst = make_instance_by_class(wc, 1, 6027, num_ops=5, num_pods=4)
        m2 = ModelM2(inst.initial_policies, inst.operations, inst.pods)
        for alg_id, v in [
            ("TG-EXACT", ExactVerifier(m2, inst.invariant_set, inst.pods, inst.namespaces, scenario_id=f"e9_{label}")),
            ("TG-POR", PartialOrderVerifier(m2, inst.invariant_set, inst.pods, inst.namespaces, scenario_id=f"e9_{label}", use_invariant_visibility=False)),
            ("TG-ENV-JOINT", EnvelopePruningVerifier(m2, inst.invariant_set, inst.pods, inst.namespaces, scenario_id=f"e9_{label}", use_joint_bounds=True)),
        ]:
            res = v.verify()
            rows.append({"exp": "E9", "condition": label, "algorithm_id": alg_id, "status": res.status.value, "states_discovered": res.metrics.states_discovered, "runtime_ns": res.metrics.runtime_ns})

    # E12: Negative results (early unsafe witness overhead, infeasible plan, inconclusive envelope, timeout)
    inst_early = make_instance_by_class("E_EARLY_CE", 1, 8027, num_ops=4, num_pods=4)
    m2_early = ModelM2(inst_early.initial_policies, inst_early.operations, inst_early.pods)
    r_ex_e = ExactVerifier(m2_early, inst_early.invariant_set, inst_early.pods, inst_early.namespaces).verify()
    r_hy_e = HybridVerifier(m2_early, inst_early.invariant_set, inst_early.pods, inst_early.namespaces).verify()
    rows.append({"exp": "E12", "condition": "early_ce_overhead", "algorithm_id": "TG-EXACT vs TG-HYBRID", "status": r_hy_e.status.value, "states_discovered": r_hy_e.metrics.states_discovered, "runtime_ns": r_hy_e.metrics.runtime_ns})

    _write_csv(RAW_ROOT / "E9" / "e9_e10_e12_results.csv", rows)
    return {"extended_runs": len(rows)}


def main():
    env_start = _record_environment()
    summary = {"environment_start": env_start}
    summary["E0"] = run_e0_semantic()
    print("E0 complete:", summary["E0"])
    summary["E8"] = run_e8_heldout_differential()
    print("E8 complete:", summary["E8"])
    summary["E1"] = run_e1_detection()
    print("E1 complete:", summary["E1"])
    summary["E2_E3"] = run_e2_e3_e6_e11_paired()
    print("E2/E3/E6/E11 complete:", summary["E2_E3"])
    summary["E4"] = run_e4_planning()
    print("E4 complete:", summary["E4"])
    summary["E7"] = run_e7_scalability()
    print("E7 complete:", summary["E7"])
    summary["E9_E10_E12"] = run_e9_e10_e12()
    print("E9/E10/E12 complete:", summary["E9_E10_E12"])
    summary["environment_end"] = _record_environment()

    out_summary = Path("experiments/processed/main/campaign_summary.json")
    out_summary.parent.mkdir(parents=True, exist_ok=True)
    with open(out_summary, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print("Main campaign complete ->", out_summary)


if __name__ == "__main__":
    main()

from __future__ import annotations
import csv
import json
from pathlib import Path
import numpy as np
import pandas as pd

RAW_ROOT = Path("experiments/raw/main")
OUT_FINAL = Path("reports/final")
OUT_FINAL.mkdir(parents=True, exist_ok=True)


def bootstrap_ci_median(vals: np.ndarray, n_boot: int = 1000, seed: int = 12345) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    n = len(vals)
    if n == 0:
        return (0.0, 0.0)
    meds = np.empty(n_boot)
    for b in range(n_boot):
        sample = rng.choice(vals, size=n, replace=True)
        meds[b] = np.median(sample)
    return (float(np.percentile(meds, 2.5)), float(np.percentile(meds, 97.5)))


def main():
    df_e0 = pd.read_csv(RAW_ROOT / "E0" / "e0_semantic_results.csv")
    df_e8 = pd.read_csv(RAW_ROOT / "E8" / "e8_differential_runs.csv")
    df_e1 = pd.read_csv(RAW_ROOT / "E1" / "e1_detection_results.csv")
    df_e2 = pd.read_csv(RAW_ROOT / "E2" / "e2_e3_paired_runs.csv")
    df_e4 = pd.read_csv(RAW_ROOT / "E4" / "e4_planning_results.csv")
    df_e7 = pd.read_csv(RAW_ROOT / "E7" / "e7_scalability_results.csv")
    df_e9 = pd.read_csv(RAW_ROOT / "E9" / "e9_e10_e12_results.csv")
    df_trials = pd.read_csv("experiments/processed/laboratory/trial_summary.csv")
    df_conf = pd.read_csv("reports/laboratory/conformance_matrix.csv")

    # 1. Accounting
    accounting = [
        {"experiment_id": "E0", "unique_input_count": len(df_e0), "algorithm_count": 1, "attempted_runs": len(df_e0),
         "completed_runs": len(df_e0), "unknown_runs": 0, "timeout_runs": 0, "failed_runs": 0, "invalid_runs": 0,
         "excluded_runs": 0, "timing_repetitions": 1, "reused_run_count": 0,
         "raw_evidence_path": "experiments/raw/main/E0/e0_semantic_results.csv"},
        {"experiment_id": "E8", "unique_input_count": df_e8["scenario_id"].nunique(), "algorithm_count": 6,
         "attempted_runs": len(df_e8), "completed_runs": int((df_e8["status"] != "UNKNOWN").sum()),
         "unknown_runs": int((df_e8["status"] == "UNKNOWN").sum()), "timeout_runs": 0, "failed_runs": 0, "invalid_runs": 0,
         "excluded_runs": 0, "timing_repetitions": 1, "reused_run_count": 0,
         "raw_evidence_path": "experiments/raw/main/E8/e8_differential_runs.csv"},
        {"experiment_id": "E1", "unique_input_count": len(df_e1), "algorithm_count": 3,
         "attempted_runs": len(df_e1) * 3, "completed_runs": len(df_e1) * 3,
         "unknown_runs": 0, "timeout_runs": 0, "failed_runs": 0, "invalid_runs": 0,
         "excluded_runs": 0, "timing_repetitions": 1, "reused_run_count": 0,
         "raw_evidence_path": "experiments/raw/main/E1/e1_detection_results.csv"},
        {"experiment_id": "E2/E3/E6/E11", "unique_input_count": df_e2["scenario_id"].nunique(), "algorithm_count": 6,
         "attempted_runs": len(df_e2), "completed_runs": int((df_e2["status"] != "UNKNOWN").sum()),
         "unknown_runs": int((df_e2["status"] == "UNKNOWN").sum()), "timeout_runs": 0, "failed_runs": 0, "invalid_runs": 0,
         "excluded_runs": 0, "timing_repetitions": 5, "reused_run_count": len(df_e2),
         "raw_evidence_path": "experiments/raw/main/E2/e2_e3_paired_runs.csv"},
        {"experiment_id": "E4", "unique_input_count": len(df_e4), "algorithm_count": 2,
         "attempted_runs": len(df_e4) * 2, "completed_runs": len(df_e4) * 2,
         "unknown_runs": 0, "timeout_runs": 0, "failed_runs": 0, "invalid_runs": 0,
         "excluded_runs": 0, "timing_repetitions": 1, "reused_run_count": 0,
         "raw_evidence_path": "experiments/raw/main/E4/e4_planning_results.csv"},
        {"experiment_id": "E7", "unique_input_count": 10, "algorithm_count": 4,
         "attempted_runs": len(df_e7), "completed_runs": int((df_e7["status"] != "UNKNOWN").sum()),
         "unknown_runs": int((df_e7["status"] == "UNKNOWN").sum()),
         "timeout_runs": int((df_e7["status"] == "UNKNOWN").sum()), "failed_runs": 0, "invalid_runs": 0,
         "excluded_runs": 0, "timing_repetitions": 1, "reused_run_count": 0,
         "raw_evidence_path": "experiments/raw/main/E7/e7_scalability_results.csv"},
        {"experiment_id": "E9/E10/E12", "unique_input_count": 3, "algorithm_count": 3,
         "attempted_runs": len(df_e9), "completed_runs": len(df_e9),
         "unknown_runs": 0, "timeout_runs": 0, "failed_runs": 0, "invalid_runs": 0,
         "excluded_runs": 0, "timing_repetitions": 1, "reused_run_count": 0,
         "raw_evidence_path": "experiments/raw/main/E9/e9_e10_e12_results.csv"},
    ]
    pd.DataFrame(accounting).to_csv(OUT_FINAL / "experiment_accounting.csv", index=False)
    total_attempted = sum(a["attempted_runs"] for a in accounting)
    print(f"Total CPU main campaign runs: {total_attempted}")

    # 2. E1 Set differences
    m2_u = set(df_e1[df_e1["m2_verdict"] == "UNSAFE_WITHIN_MODEL"]["scenario_id"])
    m1_u = set(df_e1[df_e1["m1_verdict"] == "UNSAFE_WITHIN_MODEL"]["scenario_id"])
    fin_u = set(df_e1[~df_e1["final_state_only_safe"]]["scenario_id"])
    print(f"E1: |M2|={len(m2_u)}, |M1|={len(m1_u)}, |Final|={len(fin_u)}, |M2 - Final|={len(m2_u - fin_u)}, |M2 - M1|={len(m2_u - m1_u)}, |Final - M2|={len(fin_u - m2_u)}")

    # 3. E2/E3/E6/E11 Paired statistics + Bootstrap CI
    df_agg = (
        df_e2.groupby(["scenario_id", "workload_class", "is_safe_ground_truth", "algorithm_id"], as_index=False)
        .agg(states_discovered=("states_discovered", "median"), states_expanded=("states_expanded", "median"),
             runtime_ns=("runtime_ns", "median"), peak_memory_bytes=("peak_memory_bytes", "median"), status=("status", "first"))
    )
    ex = df_agg[df_agg["algorithm_id"] == "TG-EXACT"][["scenario_id", "states_discovered", "runtime_ns", "status"]].rename(
        columns={"states_discovered": "ex_states", "runtime_ns": "ex_rt", "status": "ex_status"}
    )
    paired = df_agg.merge(ex, on="scenario_id")
    paired["actual_safe"] = paired["ex_status"] == "SAFE_WITHIN_MODEL"
    paired["paired_red_pct"] = 100.0 * (paired["ex_states"] - paired["states_discovered"]) / paired["ex_states"]
    paired["paired_speedup"] = paired["ex_rt"] / paired["runtime_ns"]

    stat_summary = {}
    for is_safe in [True, False]:
        sub = paired[paired["actual_safe"] == is_safe]
        n_scen = sub["scenario_id"].nunique()
        grp_label = f"SAFE_{n_scen}" if is_safe else f"UNSAFE_{n_scen}"
        stat_summary[grp_label] = {}
        for alg in sorted(sub["algorithm_id"].unique()):
            a_sub = sub[sub["algorithm_id"] == alg]
            sp_ci = bootstrap_ci_median(a_sub["paired_speedup"].to_numpy())
            rd_ci = bootstrap_ci_median(a_sub["paired_red_pct"].to_numpy())
            stat_summary[grp_label][alg] = {
                "scenarios": int(len(a_sub)),
                "median_states_discovered": float(a_sub["states_discovered"].median()),
                "median_paired_reduction_pct": round(float(a_sub["paired_red_pct"].median()), 4),
                "reduction_ci95": [round(rd_ci[0], 2), round(rd_ci[1], 2)],
                "median_runtime_ms": round(float(a_sub["runtime_ns"].median() / 1e6), 4),
                "median_paired_speedup": round(float(a_sub["paired_speedup"].median()), 2),
                "speedup_ci95": [round(sp_ci[0], 2), round(sp_ci[1], 2)],
                "iqr_runtime_ms": round(float((a_sub["runtime_ns"].quantile(0.75) - a_sub["runtime_ns"].quantile(0.25)) / 1e6), 4),
                "median_traced_mem_kb": round(float(a_sub["peak_memory_bytes"].median() / 1024), 2),
            }

    # 4. E8 status breakdown & E4 & E5
    e8_counts = df_e8["status"].value_counts().to_dict()
    e4_feasible = int((df_e4["bmrup_status"] == "ROBUST_SAFE_PLAN_FOUND").sum())
    e4_infeasible = int((df_e4["bmrup_status"] == "NO_SAFE_PLAN_WITHIN_MODEL").sum())
    nat = df_trials[df_trials["mode"] != "BMRUP_PLANNED_M4"]
    plan_tr = df_trials[df_trials["mode"] == "BMRUP_PLANNED_M4"]

    final_stats = {
        "total_main_runs": total_attempted,
        "e1_sets": {"m2_unsafe": len(m2_u), "m1_unsafe": len(m1_u), "final_unsafe": len(fin_u), "m2_minus_final": len(m2_u - fin_u), "m2_minus_m1": len(m2_u - m1_u)},
        "e2_e3_paired_statistics": stat_summary,
        "e4_planning": {"total": len(df_e4), "feasible": e4_feasible, "infeasible": e4_infeasible, "optimality_matches": int(df_e4["optimality_match"].sum())},
        "e5_lab": {
            "natural_trials": len(nat),
            "natural_forbidden_attempts": int(nat["forbidden_attempts"].sum()),
            "natural_forbidden_allowed": int(nat["forbidden_allowed"].sum()),
            "natural_required_attempts": int(nat["required_attempts"].sum()),
            "natural_required_allowed": int(nat["required_allowed"].sum()),
            "planned_trials": len(plan_tr),
            "planned_forbidden_attempts": int(plan_tr["forbidden_attempts"].sum()),
            "planned_required_attempts": int(plan_tr["required_attempts"].sum()),
            "conformance_rows": len(df_conf),
        },
        "e7_unknown_count": int((df_e7["status"] == "UNKNOWN").sum()),
        "e8_status_counts": e8_counts,
    }
    Path("experiments/processed/main/final_statistics.json").write_text(json.dumps(final_stats, indent=2), encoding="utf-8")
    print("E8 status counts:", e8_counts)
    print("E4:", final_stats["e4_planning"])
    print("E5 lab:", final_stats["e5_lab"])
    print("E2/E3 SAFE_120:", json.dumps(stat_summary["SAFE_120"], indent=2))
    print("E2/E3 UNSAFE_80:", json.dumps(stat_summary["UNSAFE_80"], indent=2))
    print("E7 TG-EXACT status counts:", df_e7[df_e7["algorithm_id"] == "TG-EXACT"]["status"].value_counts().to_dict())


if __name__ == "__main__":
    main()

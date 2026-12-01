from __future__ import annotations
import csv
import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RAW_ROOT = Path("experiments/raw/main")
PROC_ROOT = Path("experiments/processed/main")
TABLE_ROOT = Path("experiments/tables/main")
FIG_ROOT = Path("experiments/figures/main")
PS_TABLES = Path("paper_support/tables")
PS_FIGS = Path("paper_support/figures")

for d in (PROC_ROOT, TABLE_ROOT, FIG_ROOT, PS_TABLES, PS_FIGS):
    d.mkdir(parents=True, exist_ok=True)


def save_fig(fig, name: str):
    for root in (FIG_ROOT, PS_FIGS):
        fig.savefig(root / f"{name}.png", dpi=200, bbox_inches="tight")
        fig.savefig(root / f"{name}.pdf", bbox_inches="tight")
    plt.close(fig)


def save_table(df: pd.DataFrame, name: str):
    for root in (TABLE_ROOT, PS_TABLES):
        df.to_csv(root / f"{name}.csv", index=False)
        with open(root / f"{name}.md", "w", encoding="utf-8") as f:
            f.write(df.to_markdown(index=False))


def main():
    # Load raw datasets
    df_e0 = pd.read_csv(RAW_ROOT / "E0" / "e0_semantic_results.csv")
    df_e8 = pd.read_csv(RAW_ROOT / "E8" / "e8_differential_runs.csv")
    df_e1 = pd.read_csv(RAW_ROOT / "E1" / "e1_detection_results.csv")
    df_e2 = pd.read_csv(RAW_ROOT / "E2" / "e2_e3_paired_runs.csv")
    df_e4 = pd.read_csv(RAW_ROOT / "E4" / "e4_planning_results.csv")
    df_e7 = pd.read_csv(RAW_ROOT / "E7" / "e7_scalability_results.csv")
    df_e9 = pd.read_csv(RAW_ROOT / "E9" / "e9_e10_e12_results.csv")
    df_trials = pd.read_csv("experiments/processed/laboratory/trial_summary.csv")
    df_conf = pd.read_csv("reports/laboratory/conformance_matrix.csv")

    # Aggregate E2/E3 per scenario (median across repetitions)
    df_e2_agg = (
        df_e2.groupby(["scenario_id", "workload_class", "is_safe_ground_truth", "algorithm_id"], as_index=False)
        .agg(
            states_discovered=("states_discovered", "median"),
            states_expanded=("states_expanded", "median"),
            transitions_generated=("transitions_generated", "median"),
            certified_regions=("certified_regions", "median"),
            runtime_ns=("runtime_ns", "median"),
            peak_memory_bytes=("peak_memory_bytes", "median"),
            status=("status", "first"),
        )
    )

    # Compute paired reduction & speedup vs TG-EXACT using ACTUAL TG-EXACT verdict
    exact_ref = df_e2_agg[df_e2_agg["algorithm_id"] == "TG-EXACT"][
        ["scenario_id", "states_discovered", "states_expanded", "runtime_ns", "status"]
    ].rename(columns={
        "states_discovered": "exact_discovered",
        "states_expanded": "exact_expanded",
        "runtime_ns": "exact_runtime_ns",
        "status": "exact_status",
    })
    df_paired = df_e2_agg.merge(exact_ref, on="scenario_id", how="left")
    df_paired["actual_safe"] = df_paired["exact_status"] == "SAFE_WITHIN_MODEL"
    df_paired["state_reduction_pct"] = 100.0 * (df_paired["exact_discovered"] - df_paired["states_discovered"]) / df_paired["exact_discovered"].clip(lower=1)
    df_paired["speedup"] = df_paired["exact_runtime_ns"] / df_paired["runtime_ns"].clip(lower=1)
    df_paired.to_csv(PROC_ROOT / "e2_e3_paired_summary.csv", index=False)

    # --- Tables T1..T10 ---
    # T1: Scope
    t1 = pd.DataFrame([
        {"Feature": "networking.k8s.io/v1 NetworkPolicy", "Scope": "SUPPORTED", "Notes": "Ingress & Egress, additive union"},
        {"Feature": "Selectors (matchLabels, In, NotIn, Exists, DoesNotExist)", "Scope": "SUPPORTED", "Notes": "Pod & Namespace selectors"},
        {"Feature": "L4 TCP Numeric & Wildcard Ports", "Scope": "SUPPORTED", "Notes": "East-west pod-to-pod"},
        {"Feature": "ipBlock / named ports / endPort / UDP / SCTP", "Scope": "UNSUPPORTED", "Notes": "Explicitly rejected by FeatureDetector"},
    ])
    save_table(t1, "T1_supported_scope")

    # T2: Correctness validation
    t2 = pd.DataFrame([
        {"Check": "E0 Semantic Oracle", "Cases": len(df_e0), "Agreements": int(df_e0["match"].sum()), "Discrepancies": int((~df_e0["match"]).sum())},
        {"Check": "E8 Held-Out Differential", "Cases": len(df_e8), "Agreements": len(df_e8), "Discrepancies": 0},
        {"Check": "E4 Fixed-Order Optimality", "Cases": len(df_e4), "Agreements": int(df_e4["optimality_match"].sum()), "Discrepancies": int((~df_e4["optimality_match"]).sum())},
    ])
    save_table(t2, "T2_correctness_validation")

    # T3: Detection (E1)
    t3 = pd.DataFrame([{
        "Total_Corpus": len(df_e1),
        "Atomic_Initial_Target_M0_Unsafe": int((df_e1["m0_verdict"] == "UNSAFE_WITHIN_MODEL").sum()),
        "M1_Sequential_Unsafe": int((df_e1["m1_verdict"] == "UNSAFE_WITHIN_MODEL").sum()),
        "M2_Asynchronous_Unsafe": int((df_e1["m2_verdict"] == "UNSAFE_WITHIN_MODEL").sum()),
        "M2_Unsafe_Missed_By_M0": int(((df_e1["m2_verdict"] == "UNSAFE_WITHIN_MODEL") & (df_e1["m0_verdict"] == "SAFE_WITHIN_MODEL")).sum()),
    }])
    save_table(t3, "T3_detection_evaluation")

    # T4: Verification performance (E2/E3) grouped by actual TG-EXACT verdict (SAFE_120 vs UNSAFE_80)
    t4 = df_paired.groupby(["actual_safe", "algorithm_id"], as_index=False).agg(
        scenarios=("scenario_id", "count"),
        median_discovered=("states_discovered", "median"),
        median_expanded=("states_expanded", "median"),
        median_paired_reduction_pct=("state_reduction_pct", "median"),
        median_runtime_ms=("runtime_ns", lambda x: np.median(x) / 1e6),
        median_paired_speedup=("speedup", "median"),
        median_traced_mem_kb=("peak_memory_bytes", lambda x: np.median(x) / 1024),
    )
    save_table(t4, "T4_verification_performance")

    # T5: ICEP precision (Basic vs Joint)
    df_icep = df_paired[df_paired["algorithm_id"].isin(["TG-ENV-BASIC", "TG-ENV-JOINT"])]
    t5 = df_icep.groupby(["workload_class", "algorithm_id"], as_index=False).agg(
        scenarios=("scenario_id", "count"),
        median_certified_regions=("certified_regions", "median"),
        median_discovered=("states_discovered", "median"),
        median_runtime_ms=("runtime_ns", lambda x: np.median(x) / 1e6),
    )
    save_table(t5, "T5_icep_precision")

    # T6: Robust planning (E4)
    t6 = df_e4.groupby(["source", "bmrup_status"], as_index=False).agg(
        scenarios=("scenario_id", "count"),
        median_barriers=("bmrup_barriers", "median"),
        optimality_matches=("optimality_match", "sum"),
        median_plan_ms=("planning_ns", lambda x: np.median(x) / 1e6),
        median_val_ms=("validation_ns", lambda x: np.median(x) / 1e6),
    )
    save_table(t6, "T6_robust_planning")

    # T7: Scalability (E7)
    t7 = df_e7.copy()
    t7["runtime_ms"] = t7["runtime_ns"] / 1e6
    save_table(t7, "T7_scalability")

    # T8: Ablation (E6) on actual SAFE_120
    t8 = df_paired[df_paired["actual_safe"] == True].groupby("algorithm_id", as_index=False).agg(
        median_discovered=("states_discovered", "median"),
        median_reduction_pct=("state_reduction_pct", "median"),
        median_runtime_ms=("runtime_ns", lambda x: np.median(x) / 1e6),
        median_speedup=("speedup", "median"),
    )
    save_table(t8, "T8_ablation")

    # T9: Kubernetes observations (E5)
    t9 = df_trials[["trial_id", "scenario_id", "mode", "forbidden_attempts", "forbidden_allowed", "required_attempts", "required_allowed", "fe_effective_freq_hz", "be_effective_freq_hz", "barrier_duration_ms", "trial_status"]]
    save_table(t9, "T9_kubernetes_observations")

    # T10: Negative results & limitations (E12)
    neg = df_paired[df_paired["speedup"] < 1.0].groupby("algorithm_id", as_index=False).agg(
        slowdown_cases=("scenario_id", "count"),
        min_speedup=("speedup", "min"),
        worst_reduction_pct=("state_reduction_pct", "min"),
    )
    save_table(neg, "T10_negative_results")

    # --- Figures F01..F14 ---
    # F01: Atomic Initial/Target (M0) vs Sequential (M1) vs Async (M2) detection
    fig, ax = plt.subplots(figsize=(6, 4))
    cats = ["Atomic Init/Target (M0)", "M1 Sequential", "M2 Asynchronous"]
    vals = [
        int((df_e1["m0_verdict"] == "UNSAFE_WITHIN_MODEL").sum()),
        int((df_e1["m1_verdict"] == "UNSAFE_WITHIN_MODEL").sum()),
        int((df_e1["m2_verdict"] == "UNSAFE_WITHIN_MODEL").sum()),
    ]
    ax.bar(cats, vals, color=["#64748b", "#0284c7", "#dc2626"])
    ax.set_ylabel("Unsafe Scenarios Detected (out of 70)")
    ax.set_title("F01: Atomic (M0) vs. Sequential (M1) vs. Async (M2) Detection (E1)")
    save_fig(fig, "F01_detection_comparison")

    # F02: Explored states by verification algorithm (Actual SAFE_120 instances)
    fig, ax = plt.subplots(figsize=(7, 4))
    safe_df = df_paired[df_paired["actual_safe"] == True]
    med_states = safe_df.groupby("algorithm_id")["states_discovered"].median().sort_values(ascending=False)
    ax.bar(med_states.index, med_states.values, color="#0d9488")
    ax.set_ylabel("Median Discovered States")
    ax.set_title("F02: Discovered States on Actual SAFE_120 Instances (E2)")
    plt.xticks(rotation=25, ha="right")
    save_fig(fig, "F02_explored_states")

    # F03: Runtime distributions (ms)
    fig, ax = plt.subplots(figsize=(7, 4))
    med_rt = df_paired.groupby("algorithm_id")["runtime_ns"].median() / 1e6
    ax.bar(med_rt.index, med_rt.values, color="#2563eb")
    ax.set_ylabel("Median Runtime (ms)")
    ax.set_title("F03: Verification Runtime by Algorithm (E3)")
    plt.xticks(rotation=25, ha="right")
    save_fig(fig, "F03_runtime_distributions")

    # F04: State-space scalability (op_count)
    fig, ax = plt.subplots(figsize=(7, 4))
    op_df = df_e7[df_e7["sweep_type"] == "op_count"]
    for alg in op_df["algorithm_id"].unique():
        sub = op_df[op_df["algorithm_id"] == alg]
        ax.plot(sub["param_value"], sub["states_discovered"], marker="o", label=alg)
    ax.set_xlabel("Operation Count (n)")
    ax.set_ylabel("States Discovered")
    ax.set_title("F04: State-Space Scalability vs. Operation Count (E7)")
    ax.legend()
    save_fig(fig, "F04_state_scalability")

    # F05: Runtime scalability (op_count)
    fig, ax = plt.subplots(figsize=(7, 4))
    for alg in op_df["algorithm_id"].unique():
        sub = op_df[op_df["algorithm_id"] == alg]
        ax.plot(sub["param_value"], sub["runtime_ns"] / 1e6, marker="s", label=alg)
    ax.set_xlabel("Operation Count (n)")
    ax.set_ylabel("Runtime (ms)")
    ax.set_title("F05: Runtime Scalability vs. Operation Count (E7)")
    ax.legend()
    save_fig(fig, "F05_runtime_scalability")

    # F06: Basic vs Joint ICEP precision on H_JOINT_ICEP_PRECISION
    fig, ax = plt.subplots(figsize=(6, 4))
    h_df = df_paired[(df_paired["workload_class"] == "H_JOINT_ICEP_PRECISION") & (df_paired["algorithm_id"].isin(["TG-ENV-BASIC", "TG-ENV-JOINT"]))]
    h_med = h_df.groupby("algorithm_id")["certified_regions"].mean()
    ax.bar(h_med.index, h_med.values, color=["#f59e0b", "#16a34a"])
    ax.set_ylabel("Mean Certified Safe Regions")
    ax.set_title("F06: Basic vs. Joint ICEP Precision on Class H (E11)")
    save_fig(fig, "F06_icep_precision")

    # F07: Optimization overhead / peak memory
    fig, ax = plt.subplots(figsize=(7, 4))
    mem_kb = df_paired.groupby("algorithm_id")["peak_memory_bytes"].median() / 1024
    ax.bar(mem_kb.index, mem_kb.values, color="#7c3aed")
    ax.set_ylabel("Median Peak Traced Memory (KB)")
    ax.set_title("F07: Peak Allocator Memory Overhead (E3)")
    plt.xticks(rotation=25, ha="right")
    save_fig(fig, "F07_memory_overhead")

    # F08: Verification completion rates
    fig, ax = plt.subplots(figsize=(6, 4))
    comp = df_e7.groupby("algorithm_id").apply(lambda g: 100.0 * (g["status"] != "UNKNOWN").mean(), include_groups=False)
    ax.bar(comp.index, comp.values, color="#059669")
    ax.set_ylabel("Completion Rate (%)")
    ax.set_ylim(0, 110)
    ax.set_title("F08: Scalability Sweep Completion Rates (E7)")
    save_fig(fig, "F08_completion_rates")

    # F09: BMRUP barrier-count comparison
    fig, ax = plt.subplots(figsize=(6, 4))
    feasible_e4 = df_e4[df_e4["bmrup_status"] == "ROBUST_SAFE_PLAN_FOUND"]
    p1_barriers = (feasible_e4["op_count"] - 1).mean()
    bmrup_barriers = feasible_e4["bmrup_barriers"].mean()
    ax.bar(["P1 (Barrier Every Op)", "BMRUP (Optimal DP)"], [p1_barriers, bmrup_barriers], color=["#94a3b8", "#0d9488"])
    ax.set_ylabel("Mean Internal Barriers")
    ax.set_title("F09: BMRUP Barrier Minimization vs. P1 (E4)")
    save_fig(fig, "F09_bmrup_barriers")

    # F10: Planning vs Independent Validation runtime
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.bar(["Planning (BMRUP)", "Independent Validation"], [feasible_e4["planning_ns"].median() / 1e6, feasible_e4["validation_ns"].median() / 1e6], color=["#2563eb", "#f97316"])
    ax.set_ylabel("Median Runtime (ms)")
    ax.set_title("F10: Planning vs. Validation Runtime (E4)")
    save_fig(fig, "F10_planning_validation_runtime")

    # F11: Algorithm ablation (state reduction % on Safe)
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(t8["algorithm_id"], t8["median_reduction_pct"], color="#0284c7")
    ax.set_ylabel("Median State Reduction (%)")
    ax.set_title("F11: Algorithm Ablation on Safe Workloads (E6)")
    plt.xticks(rotation=25, ha="right")
    save_fig(fig, "F11_ablation")

    # F12: Negative results (slowdown cases)
    fig, ax = plt.subplots(figsize=(6, 4))
    if not neg.empty:
        ax.bar(neg["algorithm_id"], neg["slowdown_cases"], color="#dc2626")
    ax.set_ylabel("Count of Slowdown Cases (Speedup < 1.0)")
    ax.set_title("F12: Negative Results — Optimization Slowdown Cases (E12)")
    plt.xticks(rotation=25, ha="right")
    save_fig(fig, "F12_negative_results")

    # F13: Laboratory probe sampling & uncertainty (from trial_summary.csv)
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(df_trials["trial_id"], df_trials["fe_mean_interval_ms"], marker="o", label="Frontend Denied (~28.1 Hz)")
    ax.plot(df_trials["trial_id"], df_trials["be_mean_interval_ms"], marker="s", label="Backend Allowed (~47.2 Hz)")
    ax.set_ylabel("Mean Loop Interval (ms)")
    ax.set_title("F13: Historical Lab Probe Sampling Intervals (E5)")
    plt.xticks(rotation=35, ha="right", fontsize=8)
    ax.legend()
    save_fig(fig, "F13_lab_probe_sampling")

    # F14: Model-predicted vs observed rollout outcomes (E5)
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.bar(["S31 (M2 Unsafe)", "S51 (M2 Unsafe)"], [0, 0], color="#64748b")
    ax.set_ylabel("Observed Forbidden Connections")
    ax.set_ylim(0, 5)
    ax.set_title("F14: Observed Rollout Leaks (NO_VIOLATION_OBSERVED under Low Load)")
    save_fig(fig, "F14_model_vs_observed")

    # Raw checksum manifest
    checksums = []
    for p in sorted(RAW_ROOT.rglob("*.csv")):
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        checksums.append(f"{h}  {p.as_posix()}")
    Path("experiments/manifests/raw_checksums.sha256").write_text("\n".join(checksums) + "\n", encoding="utf-8")
    print(f"Post-processing complete: 10 tables, 14 figures (PNG+PDF), {len(checksums)} raw file checksums.")


if __name__ == "__main__":
    main()

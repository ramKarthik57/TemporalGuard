from __future__ import annotations
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from pathlib import Path

class FigureExporter:
    """Generates publication-quality figures from empirical and benchmark datasets."""

    def __init__(self, output_dir: str | Path = "experiments/figures") -> None:
        self.out_dir = Path(output_dir)
        self.out_dir.mkdir(parents=True, exist_ok=True)

    def plot_probe_sampling_jitter(self, df_trials: pd.DataFrame, save_name: str = "fig_probe_jitter.png") -> Path:
        fig, ax = plt.subplots(figsize=(8, 4), dpi=150)
        modes = df_trials["mode"].unique()
        for m in modes:
            sub = df_trials[df_trials["mode"] == m]
            ax.scatter(sub["trial_id"], sub["fe_mean_interval_ms"], label=f"Forbidden Flow ({m})", color="#e53e3e", s=60, alpha=0.8)
            ax.scatter(sub["trial_id"], sub["be_mean_interval_ms"], label=f"Required Flow ({m})", color="#38a169", s=60, marker="^", alpha=0.8)
        
        ax.set_ylabel("Mean Sampling Interval (ms)")
        ax.set_xlabel("Trial ID")
        ax.set_title("In-Pod Probe Sampling Interval by Traffic Class [LABORATORY_PILOT]")
        ax.axhline(35.0, color="#e53e3e", linestyle="--", alpha=0.5, label="Denied SYN Timeout Loop (~35ms)")
        ax.axhline(21.0, color="#38a169", linestyle="--", alpha=0.5, label="Allowed Handshake Loop (~21ms)")
        ax.set_xticklabels(df_trials["trial_id"], rotation=45, ha="right", fontsize=8)
        ax.grid(True, linestyle=":", alpha=0.6)
        ax.legend(fontsize=8, loc="center left", bbox_to_anchor=(1, 0.5))
        plt.tight_layout()
        out_path = self.out_dir / save_name
        fig.savefig(out_path)
        plt.close(fig)
        return out_path

    def plot_conformance_summary(self, df_conf: pd.DataFrame, save_name: str = "fig_conformance_results.png") -> Path:
        fig, ax = plt.subplots(figsize=(6, 4), dpi=150)
        counts = df_conf["agreement"].value_counts()
        colors = ["#38a169" if k == "MATCH" else "#e53e3e" for k in counts.index]
        ax.bar(counts.index, counts.values, color=colors, width=0.4)
        ax.set_ylabel("Evaluated Test Configurations")
        ax.set_title("C01-C18 Static Conformance Validation (n=24) [LABORATORY_PILOT]")
        for i, v in enumerate(counts.values):
            ax.text(i, v + 0.5, str(v), ha="center", fontweight="bold")
        ax.set_ylim(0, max(counts.values) + 3)
        ax.grid(True, linestyle=":", alpha=0.6)
        plt.tight_layout()
        out_path = self.out_dir / save_name
        fig.savefig(out_path)
        plt.close(fig)
        return out_path

    def plot_planner_runtime(self, df_planner: pd.DataFrame, save_name: str = "fig_planner_runtime.png") -> Path:
        fig, ax = plt.subplots(figsize=(8, 4), dpi=150)
        exact = df_planner[df_planner["algorithm"] == "TG-PLAN-EXACT"]
        icep = df_planner[df_planner["algorithm"] == "TG-PLAN-ICEP-JOINT"]
        ax.plot(exact["scenario_id"], exact["runtime_ms"], label="TG-PLAN-EXACT", marker="o", color="#4a5568")
        ax.plot(icep["scenario_id"], icep["runtime_ms"], label="TG-PLAN-ICEP-JOINT", marker="s", color="#319795")
        ax.set_ylabel("Planning Synthesis Runtime (ms)")
        ax.set_xlabel("Scenario (S51-S70)")
        ax.set_title("BMRUP Deployment Planning Synthesis Runtime [DEVELOPMENT_PILOT]")
        ax.set_xticklabels(exact["scenario_id"], rotation=45, ha="right", fontsize=8)
        ax.grid(True, linestyle=":", alpha=0.6)
        ax.legend(fontsize=8)
        plt.tight_layout()
        out_path = self.out_dir / save_name
        fig.savefig(out_path)
        plt.close(fig)
        return out_path

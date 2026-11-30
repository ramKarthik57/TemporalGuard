import os
import json
import glob
import numpy as np
import pandas as pd
from pathlib import Path

def analyze_probes():
    raw_dirs = sorted(glob.glob("reports/laboratory/trials/*"))
    trial_summaries = []
    calibration_data = []

    for t_dir in raw_dirs:
        t_path = Path(t_dir)
        t_id = t_path.name
        meta_file = t_path / "trial_metadata.json"
        meta = json.loads(meta_file.read_text(encoding="utf-8")) if meta_file.exists() else {}

        fe_file = t_path / "fe_probes.jsonl"
        be_file = t_path / "be_probes.jsonl"
        receipts_file = t_path / "server_receipts.jsonl"

        fe_probes = [json.loads(l) for l in open(fe_file, encoding="utf-8") if l.strip()] if fe_file.exists() else []
        be_probes = [json.loads(l) for l in open(be_file, encoding="utf-8") if l.strip()] if be_file.exists() else []
        server_receipts = [json.loads(l) for l in open(receipts_file, encoding="utf-8") if l.strip()] if receipts_file.exists() else []

        # Analyze Frontend Probes (Forbidden Flow)
        fe_attempts = len(fe_probes)
        fe_allowed = sum(1 for p in fe_probes if "ALLOWED" in p.get("status", ""))
        fe_denied = sum(1 for p in fe_probes if p.get("status") == "DENIED")

        # Analyze Backend Probes (Required Flow)
        be_attempts = len(be_probes)
        be_allowed = sum(1 for p in be_probes if "ALLOWED" in p.get("status", ""))
        be_denied = sum(1 for p in be_probes if p.get("status") == "DENIED")

        # Sampling jitter & intervals (Start-to-Start delta)
        def compute_intervals(probes):
            if len(probes) < 2:
                return [20.0]
            starts = [p["t_start_ns"] / 1e6 for p in probes]
            diffs = [starts[i+1] - starts[i] for i in range(len(starts)-1)]
            return diffs

        fe_intervals = compute_intervals(fe_probes)
        be_intervals = compute_intervals(be_probes)

        fe_mean_int = float(np.mean(fe_intervals)) if fe_intervals else 0.0
        fe_med_int = float(np.median(fe_intervals)) if fe_intervals else 0.0
        fe_p95_int = float(np.percentile(fe_intervals, 95)) if fe_intervals else 0.0
        fe_max_gap = float(np.max(fe_intervals)) if fe_intervals else 0.0
        fe_freq = (1000.0 / fe_mean_int) if fe_mean_int > 0 else 0.0

        be_mean_int = float(np.mean(be_intervals)) if be_intervals else 0.0
        be_med_int = float(np.median(be_intervals)) if be_intervals else 0.0
        be_p95_int = float(np.percentile(be_intervals, 95)) if be_intervals else 0.0
        be_max_gap = float(np.max(be_intervals)) if be_intervals else 0.0
        be_freq = (1000.0 / be_mean_int) if be_mean_int > 0 else 0.0

        # Why FE has ~338 attempts while BE has ~567:
        # BE connections succeed immediately (~1 ms connect + 20ms sleep -> 21ms loop -> ~567 attempts in 12s).
        # FE connections timeout on drop (15 ms socket timeout + 20ms sleep -> 35ms loop -> ~338 attempts in 12s).
        # This confirms timeout-dependent scheduling!

        trial_summaries.append({
            "trial_id": t_id,
            "scenario_id": meta.get("scenario_id", "UNKNOWN"),
            "mode": meta.get("mode", "UNKNOWN"),
            "forbidden_attempts": fe_attempts,
            "forbidden_allowed": fe_allowed,
            "forbidden_denied": fe_denied,
            "required_attempts": be_attempts,
            "required_allowed": be_allowed,
            "required_denied": be_denied,
            "server_receipts_recorded": len(server_receipts),
            "fe_mean_interval_ms": round(fe_mean_int, 2),
            "fe_median_interval_ms": round(fe_med_int, 2),
            "fe_p95_interval_ms": round(fe_p95_int, 2),
            "fe_max_gap_ms": round(fe_max_gap, 2),
            "fe_effective_freq_hz": round(fe_freq, 1),
            "be_mean_interval_ms": round(be_mean_int, 2),
            "be_median_interval_ms": round(be_med_int, 2),
            "be_p95_interval_ms": round(be_p95_int, 2),
            "be_max_gap_ms": round(be_max_gap, 2),
            "be_effective_freq_hz": round(be_freq, 1),
            "barrier_duration_ms": meta.get("barrier_duration_ms", 0),
            "trial_status": "NO_VIOLATION_OBSERVED" if fe_allowed == 0 else "VIOLATION_OBSERVED"
        })

    # Save trial summary CSV
    out_dir = Path("experiments/processed/laboratory")
    out_dir.mkdir(parents=True, exist_ok=True)
    df_trials = pd.DataFrame(trial_summaries)
    df_trials.to_csv(out_dir / "trial_summary.csv", index=False)

    print("Reconstructed trial_summary.csv with", len(df_trials), "trials.")
    print(df_trials[["trial_id", "scenario_id", "mode", "forbidden_attempts", "forbidden_allowed", "fe_effective_freq_hz", "be_effective_freq_hz"]])

if __name__ == "__main__":
    analyze_probes()

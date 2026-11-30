from __future__ import annotations
import json
import glob
import pandas as pd
from pathlib import Path
from typing import Any

class EvidenceLoader:
    """Loads and standardizes research evidence across verification, planning, and laboratory runs."""

    def __init__(self, root_dir: str | Path = ".") -> None:
        self.root = Path(root_dir)

    def load_scenario_export(self, scenario_id: str) -> dict[str, Any] | None:
        p = self.root / "reports" / "scenarios_export" / f"{scenario_id.lower()}_evidence.json"
        if not p.exists():
            return None
        with open(p, "r", encoding="utf-8") as f:
            return json.load(f)

    def load_conformance_matrix(self) -> pd.DataFrame:
        p = self.root / "reports" / "laboratory" / "conformance_matrix.csv"
        if not p.exists():
            return pd.DataFrame()
        return pd.read_csv(p)

    def load_trial_summaries(self) -> pd.DataFrame:
        p = self.root / "experiments" / "processed" / "laboratory" / "trial_summary.csv"
        if not p.exists():
            return pd.DataFrame()
        return pd.read_csv(p)

    def load_planner_benchmarks(self) -> pd.DataFrame:
        p = self.root / "reports" / "benchmarks" / "stage7_pilot" / "planner_benchmark_results.csv"
        if not p.exists():
            return pd.DataFrame()
        return pd.read_csv(p)

    def load_verifier_benchmarks(self) -> pd.DataFrame:
        p = self.root / "reports" / "benchmarks" / "stage6_pilot" / "benchmark_results.csv"
        if not p.exists():
            return pd.DataFrame()
        return pd.read_csv(p)

    def load_raw_trial_probes(self, trial_id: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
        t_path = self.root / "reports" / "laboratory" / "trials" / trial_id
        if not t_path.exists():
            return [], [], {}
        meta_file = t_path / "trial_metadata.json"
        fe_file = t_path / "fe_probes.jsonl"
        be_file = t_path / "be_probes.jsonl"
        meta = json.loads(meta_file.read_text(encoding="utf-8")) if meta_file.exists() else {}
        fe = [json.loads(l) for l in open(fe_file, encoding="utf-8") if l.strip()] if fe_file.exists() else []
        be = [json.loads(l) for l in open(be_file, encoding="utf-8") if l.strip()] if be_file.exists() else []
        return fe, be, meta
